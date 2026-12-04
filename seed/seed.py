"""Load the deterministic corpus, the demo users and the amendment rows.

Idempotent: if the documents already exist the loader exits 0 without touching
anything, so `docker compose up` twice is safe.
"""

from __future__ import annotations

import asyncio
import hashlib
from pathlib import Path

from app.core.config import settings
from app.core.db import SessionLocal, engine
from app.core.logging import configure_logging
from app.core.security import hash_password
from app.ingestion.queue import KIND_INDEX_VERSION, enqueue, process_one
from app.models.amendment import Amendment
from app.models.chunk import Chunk
from app.models.document import Document, DocumentVersion
from app.models.user import Package, User, UserPackage
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from seed import corpus_spec as S
from seed.generate import GeneratedDoc, generate_corpus

AMENDMENT_PREFIX = "1"


async def wait_for_db(attempts: int = 60) -> None:
    from sqlalchemy import text

    for attempt in range(attempts):
        try:
            async with SessionLocal() as session:
                await session.execute(text("SELECT 1"))
            return
        except Exception:  # noqa: BLE001 - startup race with the db container
            await asyncio.sleep(2)
    raise RuntimeError("Database did not become available")


async def ensure_users(session: AsyncSession) -> dict[str, User]:
    packages: dict[str, Package] = {}
    for code, name in S.PACKAGES:
        package = await session.scalar(select(Package).where(Package.code == code))
        if package is None:
            package = Package(code=code, name=name)
            session.add(package)
            await session.flush()
        packages[code] = package

    users: dict[str, User] = {}
    for email, role, name, package_codes in S.USERS:
        user = await session.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email,
                role=role,
                name=name,
                password_hash=hash_password(settings.demo_password),
            )
            session.add(user)
            await session.flush()
        users[email] = user
        for code in package_codes:
            exists = await session.scalar(
                select(UserPackage).where(
                    UserPackage.user_id == user.id,
                    UserPackage.package_id == packages[code].id,
                )
            )
            if exists is None:
                session.add(UserPackage(user_id=user.id, package_id=packages[code].id))

    await session.commit()
    return users


async def has_documents(session: AsyncSession) -> bool:
    count = await session.scalar(select(func.count(Document.id)))
    return bool(count)


async def create_documents(
    session: AsyncSession, docs: list[GeneratedDoc], admin: User
) -> dict[str, Document]:
    packages = {
        p.code: p for p in (await session.scalars(select(Package))).all()
    }
    created: dict[str, Document] = {}

    for generated in docs:
        data = generated.path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        from app.domain.authority import authority_for

        document = Document(
            title=generated.title,
            doc_type=generated.doc_type,
            authority=authority_for(generated.doc_type),
            issue_date=_date(generated.issue_date),
            effective_date=_date(generated.effective_date),
            package_scope=packages[generated.package_code].id
            if generated.package_code
            else None,
            status="queued",
            created_by=admin.id,
        )
        session.add(document)
        await session.flush()

        version = DocumentVersion(
            document_id=document.id,
            version_no=1,
            file_path=str(generated.path),
            sha256=digest,
            is_active=False,
            status="queued",
        )
        session.add(version)
        await session.flush()
        await enqueue(session, KIND_INDEX_VERSION, {"version_id": str(version.id)})
        created[generated.title] = document

    await session.commit()
    return created


def _date(value: str):
    from datetime import date

    return date.fromisoformat(value)


async def drain_queue(session: AsyncSession, limit: int = 200) -> int:
    processed = 0
    while processed < limit:
        if not await process_one(session):
            break
        processed += 1
    return processed


async def wait_until_indexed(session: AsyncSession, timeout: float = 900.0) -> None:
    """The worker may be indexing in parallel; amendments need the circular
    chunks to exist before they can point at them."""
    deadline = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < deadline:
        pending = await session.scalar(
            select(func.count(Document.id)).where(
                Document.status.in_(["queued", "processing"])
            )
        )
        if not pending:
            return
        await asyncio.sleep(2)
    print("WARNING: timed out waiting for indexing; amendments may lack citations")


async def create_amendments(
    session: AsyncSession, documents: dict[str, Document]
) -> int:
    existing = await session.scalar(select(func.count(Amendment.id)))
    if existing:
        return int(existing)

    by_circular: dict[str, Amendment] = {}

    for spec in S.AMENDMENTS:
        circular = documents.get(f"Circular {spec.circular}")
        target = documents.get(spec.target_title)
        if circular is None or target is None:
            raise RuntimeError(f"Missing document for amendment {spec.circular}")

        chunk = await session.scalar(
            select(Chunk)
            .where(
                Chunk.document_id == circular.id,
                Chunk.content.ilike(f"%{spec.new_text}%"),
            )
            .limit(1)
        )
        if chunk is None:
            chunk = await session.scalar(
                select(Chunk).where(Chunk.document_id == circular.id).limit(1)
            )

        amendment = Amendment(
            circular_document_id=circular.id,
            target_document_id=target.id,
            target_clause_no=spec.clause,
            change_type="modify",
            effective_date=_date(spec.effective),
            change_summary=spec.summary,
            old_text=spec.old_text,
            new_text=spec.new_text,
            circular_clause_no=AMENDMENT_PREFIX,
            circular_chunk_id=chunk.id if chunk else None,
            superseded_by=None,
        )
        session.add(amendment)
        await session.flush()
        by_circular[spec.circular] = amendment

    # a later circular that changes what an earlier one changed forms a chain
    for spec in S.AMENDMENTS:
        if spec.supersedes:
            earlier = by_circular.get(spec.supersedes)
            if earlier is not None:
                earlier.superseded_by = by_circular[spec.circular].id

    await session.commit()
    return len(S.AMENDMENTS)


async def summary(session: AsyncSession) -> dict[str, int]:
    async def count(model) -> int:
        return int(await session.scalar(select(func.count()).select_from(model)) or 0)

    return {
        "users": await count(User),
        "packages": await count(Package),
        "documents": await count(Document),
        "versions": await count(DocumentVersion),
        "chunks": await count(Chunk),
        "amendments": await count(Amendment),
    }


async def run(force: bool = False) -> None:
    configure_logging()
    await wait_for_db()

    async with SessionLocal() as session:
        users = await ensure_users(session)
        admin = users["admin@demo.com"]

        if await has_documents(session) and not force:
            print("Corpus already present — nothing to do (idempotent seed).")
            print(await summary(session))
            return

        target = Path(settings.pdf_dir) / "seed"
        print(f"Generating corpus into {target} ...")
        docs = generate_corpus(target)
        total_pages = sum(d.pages for d in docs)
        print(f"  {len(docs)} PDFs, {total_pages} pages")

        documents = await create_documents(session, docs, admin)
        print("Indexing (extract → chunk → embed) ...")
        processed = await drain_queue(session)
        print(f"  processed {processed} jobs in this process")
        await wait_until_indexed(session)

        amendments = await create_amendments(session, documents)
        print(f"  {amendments} amendment rows")

        counts = await summary(session)
        print("Seed complete:", counts)
        print()
        print(f"Demo accounts (password: {settings.demo_password})")
        for email, role, name, packages in S.USERS:
            print(f"  {email:24s} {role:12s} {','.join(packages) or 'all packages':14s} {name}")


async def _main() -> None:
    try:
        await run()
    finally:
        await engine.dispose()


def main() -> None:
    asyncio.run(_main())


if __name__ == "__main__":
    main()

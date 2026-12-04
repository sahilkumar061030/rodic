"""Small builders so each test states only the fact it cares about."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.domain.authority import authority_for
from app.ingestion.embed import hash_vector
from app.models.chunk import Chunk
from app.models.document import Document, DocumentVersion
from app.models.user import Package, User, UserPackage

TODAY = date(2025, 12, 1)


async def make_package(session: AsyncSession, code: str) -> Package:
    package = Package(code=code, name=f"Package {code}")
    session.add(package)
    await session.flush()
    return package


async def make_user(
    session: AsyncSession,
    email: str,
    role: str = "engineer",
    packages: list[Package] | None = None,
) -> User:
    user = User(
        email=email,
        name=email.split("@")[0],
        role=role,
        password_hash=hash_password("Demo@1234"),
    )
    session.add(user)
    await session.flush()
    for package in packages or []:
        session.add(UserPackage(user_id=user.id, package_id=package.id))
    await session.flush()
    return user


async def make_document(
    session: AsyncSession,
    *,
    title: str,
    doc_type: str = "specification",
    effective_date: date = date(2024, 2, 1),
    package_scope: uuid.UUID | None = None,
    file_path: str = "/tmp/fixture.pdf",
    sha256: str | None = None,
) -> Document:
    document = Document(
        title=title,
        doc_type=doc_type,
        authority=authority_for(doc_type),
        issue_date=effective_date,
        effective_date=effective_date,
        package_scope=package_scope,
        status="ready",
    )
    session.add(document)
    await session.flush()

    version = DocumentVersion(
        document_id=document.id,
        version_no=1,
        file_path=file_path,
        sha256=sha256 or uuid.uuid4().hex,
        is_active=True,
        status="ready",
        indexed_at=datetime.now(tz=UTC),
    )
    session.add(version)
    await session.flush()

    document.current_version_id = version.id
    await session.flush()
    return document


async def current_version(session: AsyncSession, document: Document) -> DocumentVersion:
    version = await session.get(DocumentVersion, document.current_version_id)
    assert version is not None
    return version


async def make_chunk(
    session: AsyncSession,
    document: Document,
    content: str,
    *,
    page: int = 1,
    page_end: int | None = None,
    clause_no: str | None = None,
    chunk_type: str = "text",
    table_json: dict[str, Any] | None = None,
    bbox_json: dict[str, Any] | None = None,
    is_active: bool = True,
) -> Chunk:
    version = await current_version(session, document)
    chunk = Chunk(
        id=uuid.uuid4(),
        document_version_id=version.id,
        document_id=document.id,
        page_start=page,
        page_end=page_end or page,
        clause_no=clause_no,
        chunk_type=chunk_type,
        content=content,
        table_json=table_json,
        package_scope=document.package_scope,
        effective_date=document.effective_date,
        is_active=is_active,
        embedding=hash_vector(content),
        bbox_json=bbox_json,
        token_count=max(1, len(content) // 4),
    )
    session.add(chunk)
    await session.flush()
    return chunk

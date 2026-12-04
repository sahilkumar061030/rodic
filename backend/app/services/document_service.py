"""Document lifecycle: create, replace, list, fetch. All access checks live
here so no route has to remember them."""

from __future__ import annotations

import hashlib
import uuid
from datetime import date
from pathlib import Path

import fitz
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError, NotFound
from app.domain.access import AccessScope, document_predicate
from app.domain.authority import authority_for
from app.ingestion.queue import KIND_INDEX_VERSION, enqueue
from app.models.document import DOC_TYPES, Document, DocumentVersion
from app.models.user import User

ALLOWED_DOC_TYPES = set(DOC_TYPES)


def _validate_pdf(data: bytes) -> int:
    if not data:
        raise AppError("empty_file", "The uploaded file is empty")
    if len(data) > settings.upload_max_bytes:
        raise AppError(
            "file_too_large",
            f"PDF exceeds the {settings.upload_max_bytes // (1024 * 1024)} MB limit",
            413,
        )
    if not data.startswith(b"%PDF-"):
        raise AppError("invalid_pdf", "The file is not a PDF (missing %PDF- header)")
    try:
        doc = fitz.open(stream=data, filetype="pdf")
        pages = doc.page_count
        doc.close()
    except Exception as exc:  # noqa: BLE001
        raise AppError("invalid_pdf", f"Could not read the PDF: {exc}") from exc
    if pages == 0:
        raise AppError("invalid_pdf", "The PDF has no pages")
    if pages > settings.max_pages:
        raise AppError(
            "too_many_pages",
            f"PDF has {pages} pages; the limit is {settings.max_pages}",
        )
    return pages


def _store(data: bytes) -> tuple[Path, str]:
    settings.pdf_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(data).hexdigest()
    path = settings.pdf_dir / f"{uuid.uuid4()}.pdf"
    path.write_bytes(data)
    return path, digest


async def create_document(
    session: AsyncSession,
    creator: User,
    *,
    title: str,
    doc_type: str,
    issue_date: date,
    effective_date: date,
    package_scope: uuid.UUID | None,
    data: bytes,
) -> Document:
    if doc_type not in ALLOWED_DOC_TYPES:
        raise AppError("invalid_doc_type", f"doc_type must be one of {sorted(ALLOWED_DOC_TYPES)}")
    _validate_pdf(data)
    path, digest = _store(data)

    document = Document(
        title=title.strip(),
        doc_type=doc_type,
        authority=authority_for(doc_type),
        issue_date=issue_date,
        effective_date=effective_date,
        package_scope=package_scope,
        status="queued",
        created_by=creator.id,
    )
    session.add(document)
    await session.flush()

    version = DocumentVersion(
        document_id=document.id,
        version_no=1,
        file_path=str(path),
        sha256=digest,
        is_active=False,
        status="queued",
    )
    session.add(version)
    await session.flush()

    await enqueue(session, KIND_INDEX_VERSION, {"version_id": str(version.id)})
    await session.commit()
    return document


async def replace_document(
    session: AsyncSession, document_id: uuid.UUID, data: bytes
) -> DocumentVersion:
    document = await session.get(Document, document_id)
    if document is None:
        raise NotFound("Document not found")

    _validate_pdf(data)
    path, digest = _store(data)

    existing = (
        await session.scalars(
            select(DocumentVersion.sha256).where(DocumentVersion.document_id == document_id)
        )
    ).all()
    if digest in set(existing):
        raise AppError(
            "duplicate_version",
            "This exact file is already a version of this document",
            409,
        )

    highest = (
        await session.scalars(
            select(DocumentVersion.version_no)
            .where(DocumentVersion.document_id == document_id)
            .order_by(DocumentVersion.version_no.desc())
            .limit(1)
        )
    ).first() or 0

    version = DocumentVersion(
        document_id=document_id,
        version_no=highest + 1,
        file_path=str(path),
        sha256=digest,
        is_active=False,
        status="queued",
    )
    session.add(version)
    document.status = "queued"
    document.status_reason = None
    await session.flush()

    await enqueue(session, KIND_INDEX_VERSION, {"version_id": str(version.id)})
    await session.commit()
    return version


async def get_document(
    session: AsyncSession, document_id: uuid.UUID, scope: AccessScope
) -> Document:
    """404, never 403: an unauthorised document must be indistinguishable from
    one that does not exist."""
    document = await session.scalar(
        select(Document).where(Document.id == document_id, document_predicate(scope))
    )
    if document is None:
        raise NotFound("Document not found")
    return document


async def list_documents(
    session: AsyncSession,
    scope: AccessScope,
    *,
    status: str | None = None,
    doc_type: str | None = None,
) -> list[Document]:
    stmt = select(Document).where(document_predicate(scope))
    if status:
        stmt = stmt.where(Document.status == status)
    if doc_type:
        stmt = stmt.where(Document.doc_type == doc_type)
    stmt = stmt.order_by(Document.created_at.desc())
    return list((await session.scalars(stmt)).all())


async def versions_for(session: AsyncSession, document_id: uuid.UUID) -> list[DocumentVersion]:
    return list(
        (
            await session.scalars(
                select(DocumentVersion)
                .where(DocumentVersion.document_id == document_id)
                .order_by(DocumentVersion.version_no.desc())
            )
        ).all()
    )


async def file_for(
    session: AsyncSession,
    document_id: uuid.UUID,
    scope: AccessScope,
    version_id: uuid.UUID | None = None,
) -> tuple[Path, DocumentVersion]:
    document = await get_document(session, document_id, scope)
    target = version_id or document.current_version_id
    if target is None:
        raise NotFound("Document has no indexed version yet")
    version = await session.get(DocumentVersion, target)
    if version is None or version.document_id != document.id:
        raise NotFound("Version not found")
    path = Path(version.file_path)
    if not path.exists():
        raise NotFound("Stored file is missing")
    return path, version

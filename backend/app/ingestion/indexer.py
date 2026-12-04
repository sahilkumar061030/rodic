"""Index one document version.

The swap is a single transaction with a fixed order, because the DB trigger
refuses an active chunk that does not belong to the document's current version:

    delete old chunks of this version -> insert new (inactive)
    -> deactivate every chunk of the document -> point the document at this version
    -> activate this version's chunks -> flip the version flags
"""

from __future__ import annotations

import uuid

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import get_clock
from app.core.config import settings
from app.core.logging import get_logger
from app.ingestion.chunk import build_chunks
from app.ingestion.embed import embed_texts
from app.ingestion.extract import extract_pdf
from app.models.chunk import Chunk
from app.models.document import Document, DocumentVersion

log = get_logger(__name__)

NAMESPACE = uuid.UUID("6f9619ff-8b86-d011-b42d-00c04fc964ff")


def deterministic_chunk_id(sha256: str, page: int, index: int) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, f"{sha256}:{page}:{index}")


async def index_version(session: AsyncSession, version_id: uuid.UUID) -> int:
    version = await session.get(DocumentVersion, version_id)
    if version is None:
        raise ValueError(f"Document version {version_id} not found")
    document = await session.get(Document, version.document_id)
    if document is None:
        raise ValueError(f"Document {version.document_id} not found")

    version.status = "processing"
    document.status = "processing"
    document.status_reason = None
    await session.commit()

    try:
        extracted = await _extract(version.file_path)
        drafts = build_chunks(extracted.blocks)
        if not drafts:
            raise ValueError("No extractable text in the PDF (empty or image-only)")

        vectors = embed_texts([draft.content for draft in drafts])

        await session.execute(
            delete(Chunk).where(Chunk.document_version_id == version_id)
        )

        rows: list[Chunk] = []
        for index, draft in enumerate(drafts):
            rows.append(
                Chunk(
                    id=deterministic_chunk_id(version.sha256, draft.page_start, index),
                    document_version_id=version.id,
                    document_id=document.id,
                    page_start=draft.page_start,
                    page_end=draft.page_end,
                    clause_no=draft.clause_no,
                    chunk_type=draft.chunk_type,
                    content=draft.content,
                    table_json=draft.table_json,
                    package_scope=document.package_scope,
                    effective_date=document.effective_date,
                    is_active=False,
                    embedding=vectors[index],
                    bbox_json=draft.bbox_json,
                    token_count=draft.token_count,
                )
            )
        session.add_all(rows)
        await session.flush()

        # R3: one transaction, pointer swapped only after the new chunks exist
        await session.execute(
            update(Chunk)
            .where(Chunk.document_id == document.id)
            .values(is_active=False)
        )
        document.current_version_id = version.id
        await session.flush()
        await session.execute(
            update(Chunk)
            .where(Chunk.document_version_id == version.id)
            .values(is_active=True)
        )
        await session.execute(
            update(DocumentVersion)
            .where(
                DocumentVersion.document_id == document.id,
                DocumentVersion.id != version.id,
            )
            .values(is_active=False)
        )

        version.is_active = True
        version.status = "ready"
        version.failure_reason = None
        version.indexed_at = get_clock().now()
        version.page_count = extracted.page_count
        version.chunk_count = len(rows)
        version.meta = {
            "ocr_pages": extracted.ocr_pages,
            "tables": sum(1 for d in drafts if d.chunk_type == "table"),
            "ocr_chunks": sum(1 for d in drafts if d.chunk_type == "ocr"),
        }
        document.status = "ready"
        document.status_reason = None

        await session.commit()
        log.info(
            "indexed_version",
            document_id=str(document.id),
            version_id=str(version.id),
            chunks=len(rows),
            pages=extracted.page_count,
        )
        return len(rows)

    except Exception as exc:  # noqa: BLE001 - any failure must become a readable status
        await session.rollback()
        await _mark_failed(session, version_id, f"{type(exc).__name__}: {exc}")
        raise


async def _extract(file_path: str):
    return extract_pdf(file_path)


async def _mark_failed(session: AsyncSession, version_id: uuid.UUID, reason: str) -> None:
    version = await session.get(DocumentVersion, version_id, populate_existing=True)
    if version is None:
        return
    document = await session.get(
        Document, version.document_id, populate_existing=True
    )
    version.status = "failed"
    version.failure_reason = reason[:2000]
    if document is not None and document.current_version_id != version.id:
        document.status = "failed"
        document.status_reason = reason[:2000]
    await session.commit()


async def ready_versions(session: AsyncSession) -> list[DocumentVersion]:
    return list(
        (
            await session.scalars(
                select(DocumentVersion).where(DocumentVersion.status == "ready")
            )
        ).all()
    )


def max_pages_allowed() -> int:
    return settings.max_pages

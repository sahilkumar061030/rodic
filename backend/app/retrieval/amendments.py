"""Turn amendment rows into answers-ready resolutions, inside the allowed set."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.access import AccessScope, document_predicate
from app.domain.amendments import AmendmentResolution, chain_titles, terminal_rows
from app.domain.scored import ScoredChunk
from app.models.amendment import Amendment
from app.models.chunk import Chunk
from app.models.document import Document


async def resolve_for_chunks(
    session: AsyncSession,
    chunks: list[ScoredChunk],
    scope: AccessScope,
    as_on: date,
) -> list[AmendmentResolution]:
    targets = [(c.document_id, c.clause_no) for c in chunks if c.clause_no]
    if not targets:
        return []

    doc_ids = {doc_id for doc_id, _ in targets}
    clause_nos = {clause for _, clause in targets if clause}

    stmt = (
        select(Amendment)
        .join(Document, Document.id == Amendment.circular_document_id)
        .where(
            Amendment.target_document_id.in_(doc_ids),
            Amendment.target_clause_no.in_(clause_nos),
            Amendment.effective_date <= as_on,
            document_predicate(scope),
        )
        .order_by(Amendment.effective_date.asc())
    )
    rows = list((await session.scalars(stmt)).all())
    if not rows:
        return []

    resolvable = {
        (c.document_id, c.clause_no) for c in chunks if c.clause_no
    }
    rows = [r for r in rows if (r.target_document_id, r.target_clause_no) in resolvable]

    by_id = {r.id: r for r in rows}
    circular_ids = {r.circular_document_id for r in rows}
    titles = {
        doc.id: doc.title
        for doc in (
            await session.scalars(select(Document).where(Document.id.in_(circular_ids)))
        ).all()
    }

    circular_chunk_ids = {r.circular_chunk_id for r in rows if r.circular_chunk_id}
    pages: dict[uuid.UUID, int] = {}
    if circular_chunk_ids:
        for chunk in (
            await session.scalars(select(Chunk).where(Chunk.id.in_(circular_chunk_ids)))
        ).all():
            pages[chunk.id] = chunk.page_start

    resolutions: list[AmendmentResolution] = []
    for row in terminal_rows(rows, as_on):
        page = pages.get(row.circular_chunk_id) if row.circular_chunk_id else None
        resolutions.append(
            AmendmentResolution(
                target_clause_no=row.target_clause_no or "",
                change_type=row.change_type,
                circular_id=row.circular_document_id,
                circular_title=titles.get(row.circular_document_id, "Circular"),
                circular_chunk_id=row.circular_chunk_id,
                circular_page=page or 1,
                effective_date=row.effective_date,
                old_text=row.old_text,
                new_text=row.new_text,
                summary=row.change_summary,
                chain=chain_titles(row, by_id),
            )
        )
    return resolutions

"""Vector arm + keyword arm, both carrying the same access predicate, fused by RRF."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.domain.access import chunk_predicate
from app.domain.scored import RetrievalContext, ScoredChunk
from app.models.chunk import Chunk
from app.models.document import Document
from app.retrieval.rrf import order, rrf


def _base_filters(ctx: RetrievalContext) -> list:
    return [
        Chunk.is_active.is_(True),
        Chunk.effective_date <= ctx.as_on,
        chunk_predicate(ctx.scope),
    ]


async def vector_candidates(
    session: AsyncSession, ctx: RetrievalContext, embedding: list[float]
) -> list[tuple[UUID, float]]:
    distance = Chunk.embedding.cosine_distance(embedding)
    stmt = (
        select(Chunk.id, (1.0 - distance).label("score"))
        .where(*_base_filters(ctx), Chunk.embedding.is_not(None))
        .order_by(distance.asc())
        .limit(settings.top_k_vector)
    )
    rows = (await session.execute(stmt)).all()
    return [(row[0], float(row[1] or 0.0)) for row in rows]


async def keyword_candidates(
    session: AsyncSession, ctx: RetrievalContext
) -> list[tuple[UUID, float]]:
    tsquery = func.websearch_to_tsquery("english", ctx.query)
    rank = func.ts_rank_cd(Chunk.tsv, tsquery)
    stmt = (
        select(Chunk.id, rank.label("score"))
        .where(*_base_filters(ctx), Chunk.tsv.op("@@")(tsquery))
        .order_by(rank.desc())
        .limit(settings.top_k_keyword)
    )
    rows = (await session.execute(stmt)).all()
    return [(row[0], float(row[1] or 0.0)) for row in rows]


async def load_chunks(
    session: AsyncSession, ctx: RetrievalContext, chunk_ids: list[UUID]
) -> dict[UUID, ScoredChunk]:
    """Re-read full rows through the same predicate: the ACL is applied twice."""
    if not chunk_ids:
        return {}
    stmt = (
        select(Chunk, Document.title, Document.doc_type, Document.authority)
        .join(Document, Document.id == Chunk.document_id)
        .where(
            Chunk.id.in_(chunk_ids),
            Chunk.is_active.is_(True),
            Chunk.effective_date <= ctx.as_on,
            chunk_predicate(ctx.scope),
            Document.current_version_id == Chunk.document_version_id,
        )
    )
    rows = (await session.execute(stmt)).all()
    out: dict[UUID, ScoredChunk] = {}
    for chunk, title, doc_type, authority in rows:
        out[chunk.id] = ScoredChunk(
            chunk_id=chunk.id,
            document_id=chunk.document_id,
            title=title,
            doc_type=doc_type,
            page_start=chunk.page_start,
            page_end=chunk.page_end,
            clause_no=chunk.clause_no,
            chunk_type=chunk.chunk_type,
            content=chunk.content,
            effective_date=chunk.effective_date,
            authority=authority,
            table_json=chunk.table_json,
            bbox_json=chunk.bbox_json,
        )
    return out


async def hybrid_search(
    session: AsyncSession, ctx: RetrievalContext, embedding: list[float]
) -> tuple[list[ScoredChunk], int, int]:
    vector_hits = await vector_candidates(session, ctx, embedding)
    keyword_hits = await keyword_candidates(session, ctx)

    fused = rrf(
        [[cid for cid, _ in vector_hits], [cid for cid, _ in keyword_hits]],
        k=settings.rrf_k,
    )
    ranked = order(fused, limit=max(ctx.top_k, settings.retrieval_top_k))

    chunks = await load_chunks(session, ctx, ranked)
    vector_scores = dict(vector_hits)
    keyword_scores = dict(keyword_hits)

    out: list[ScoredChunk] = []
    for chunk_id in ranked:
        chunk = chunks.get(chunk_id)
        if chunk is None:
            continue
        chunk.vector_score = vector_scores.get(chunk_id)
        chunk.keyword_score = keyword_scores.get(chunk_id)
        chunk.fused_score = fused.get(chunk_id)
        if chunk.vector_score is not None and chunk.keyword_score is not None:
            chunk.source = "both"
        elif chunk.vector_score is not None:
            chunk.source = "vector"
        else:
            chunk.source = "keyword"
        out.append(chunk)
        if len(out) >= ctx.top_k:
            break

    return out, len(vector_hits), len(keyword_hits)

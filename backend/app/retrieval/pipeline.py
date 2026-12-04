"""The retrieval pipeline. This is the file the panel should be walked through.

1. access predicate        4. hybrid search + RRF
2. follow-up rewrite       5. amendment resolution
3. variant / exact clause  6. threshold gate
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.domain.scored import RetrievalContext, RetrievalResult, ScoredChunk
from app.domain.variants.base import Variant
from app.ingestion.embed import embed_query
from app.retrieval.amendments import resolve_for_chunks
from app.retrieval.hybrid import hybrid_search

log = get_logger(__name__)


async def retrieve(
    session: AsyncSession, ctx: RetrievalContext, variant: Variant
) -> RetrievalResult:
    exact_hit = False
    chunks: list[ScoredChunk] = []
    exact_clauses: list[str] = []

    if variant.applies(ctx.query):
        candidates = await variant.candidates(session, ctx)
        if candidates:
            exact_hit = True
            chunks = variant.finalize(ctx.query, candidates)
            exact_clauses = sorted({c.clause_no for c in chunks if c.clause_no})

    vector_hits = keyword_hits = 0
    if not chunks:
        chunks, vector_hits, keyword_hits = await hybrid_search(
            session, ctx, embed_query(ctx.query)
        )

    best_cosine = max((c.vector_score or 0.0) for c in chunks) if chunks else 0.0
    below_threshold = (not exact_hit) and best_cosine < ctx.min_cosine

    amendments = await resolve_for_chunks(session, chunks, ctx.scope, ctx.as_on)

    result = RetrievalResult(
        chunks=chunks,
        allowed_ids=frozenset(c.chunk_id for c in chunks),
        best_cosine=best_cosine,
        below_threshold=below_threshold,
        amendments=amendments,
        exact_hit=exact_hit,
        exact_clauses=exact_clauses,
        vector_hits=vector_hits,
        keyword_hits=keyword_hits,
    )

    log.info(
        "retrieval",
        query_len=len(ctx.query),
        exact=exact_hit,
        chunks=len(chunks),
        best_cosine=round(best_cosine, 4),
        below_threshold=below_threshold,
        amendments=len(amendments),
    )
    return result

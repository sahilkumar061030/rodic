"""Generic exact-clause entry point.

Variant A owns the policy (which phrasings count, how ranges expand, how the
result is ordered); this module gives the rest of the code one stable call.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.scored import RetrievalContext, ScoredChunk
from app.domain.variants.variant_a import detect_clauses, exact_lookup


async def lookup(
    session: AsyncSession, ctx: RetrievalContext, clause_nos: list[str] | None = None
) -> list[ScoredChunk]:
    return await exact_lookup(session, ctx, clause_nos or detect_clauses(ctx.query))

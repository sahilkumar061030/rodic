"""Variant D — same-rank disagreement is surfaced, never resolved silently.

``documents.authority`` already encodes the rank and ``domain/authority.py``
already answers "same rank?". The missing piece is grouping retrieved chunks by
(authority, clause) and emitting a conflict block when two documents of equal
authority disagree and neither amends the other.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.scored import RetrievalContext, ScoredChunk


class VariantD:
    code = "D"
    name = "Surface conflicting same-rank documents"
    pending = True

    def applies(self, query: str) -> bool:
        return False

    async def candidates(
        self, session: AsyncSession, ctx: RetrievalContext
    ) -> list[ScoredChunk]:
        raise NotImplementedError("Variant D is architected but not implemented")

    def finalize(self, query: str, picked: list[ScoredChunk]) -> list[ScoredChunk]:
        return picked

    def answer_verbatim(self) -> bool:
        return False


VARIANT = VariantD()

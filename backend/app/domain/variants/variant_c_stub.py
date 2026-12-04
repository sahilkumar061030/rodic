"""Variant C — "as on" date limits answers to documents and amendments in force.

The storage and query support already exists (``chunks.effective_date``,
``amendments.effective_date``, ``RetrievalContext.as_on``); what is missing is
the UI contract for pinning a conversation to a date and the answer wording.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.scored import RetrievalContext, ScoredChunk


class VariantC:
    code = "C"
    name = "Time-travel (as on date)"
    pending = True

    def applies(self, query: str) -> bool:
        return False

    async def candidates(
        self, session: AsyncSession, ctx: RetrievalContext
    ) -> list[ScoredChunk]:
        raise NotImplementedError("Variant C is architected but not implemented")

    def finalize(self, query: str, picked: list[ScoredChunk]) -> list[ScoredChunk]:
        return picked

    def answer_verbatim(self) -> bool:
        return False


VARIANT = VariantC()

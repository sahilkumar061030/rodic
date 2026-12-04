"""Variant B — table questions answered from the right row *and* column.

Architected, not implemented. The pipeline calls ``candidates`` only when
``applies`` is true, so shipping this stub is safe: the app falls back to
hybrid retrieval. To implement, return the table chunk plus the row index the
question refers to and surface ``table_json.rows[row_index]`` in the answer.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.scored import RetrievalContext, ScoredChunk


class VariantB:
    code = "B"
    name = "Table row + column answers"
    pending = True

    def applies(self, query: str) -> bool:
        return False

    async def candidates(
        self, session: AsyncSession, ctx: RetrievalContext
    ) -> list[ScoredChunk]:
        raise NotImplementedError("Variant B is architected but not implemented")

    def finalize(self, query: str, picked: list[ScoredChunk]) -> list[ScoredChunk]:
        return picked

    def answer_verbatim(self) -> bool:
        return False


VARIANT = VariantB()

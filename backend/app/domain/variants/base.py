from __future__ import annotations

from typing import Protocol, runtime_checkable

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.scored import RetrievalContext, ScoredChunk


@runtime_checkable
class Variant(Protocol):
    """The seam the panel can change live.

    A variant may take over candidate selection for a query it recognises, and
    say whether its passages may be answered verbatim (bypassing generation).
    """

    code: str
    name: str
    pending: bool

    def applies(self, query: str) -> bool: ...

    async def candidates(
        self, session: AsyncSession, ctx: RetrievalContext
    ) -> list[ScoredChunk]: ...

    def finalize(self, query: str, picked: list[ScoredChunk]) -> list[ScoredChunk]: ...

    def answer_verbatim(self) -> bool: ...

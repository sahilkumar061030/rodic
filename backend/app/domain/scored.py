from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any
from uuid import UUID

from app.domain.access import AccessScope


@dataclass
class ScoredChunk:
    """One retrieved passage. Everything shown to a user is rendered from this."""

    chunk_id: UUID
    document_id: UUID
    title: str
    doc_type: str
    page_start: int
    page_end: int
    clause_no: str | None
    chunk_type: str
    content: str
    effective_date: date
    authority: int = 4
    table_json: dict[str, Any] | None = None
    bbox_json: dict[str, Any] | None = None
    vector_score: float | None = None
    keyword_score: float | None = None
    fused_score: float | None = None
    source: str = "vector"

    @property
    def page(self) -> int:
        return self.page_start

    @property
    def page_label(self) -> str:
        return (
            str(self.page_start)
            if self.page_start == self.page_end
            else f"{self.page_start}-{self.page_end}"
        )


@dataclass(frozen=True)
class RetrievalContext:
    query: str
    scope: AccessScope
    as_on: date
    top_k: int = 5
    min_cosine: float = 0.30


@dataclass
class RetrievalResult:
    chunks: list[ScoredChunk] = field(default_factory=list)
    allowed_ids: frozenset[UUID] = frozenset()
    best_cosine: float = 0.0
    below_threshold: bool = False
    amendments: list[Any] = field(default_factory=list)
    exact_hit: bool = False
    exact_clauses: list[str] = field(default_factory=list)
    vector_hits: int = 0
    keyword_hits: int = 0

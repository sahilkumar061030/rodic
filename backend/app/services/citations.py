"""Server-side grounding. The model proposes chunk_ids; this decides what a
user is allowed to see.

A statement is dropped when it cites nothing, cites something that was not
retrieved, or cites a chunk outside the caller's authorised set. Dropped
statements are counted, never shown.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from app.domain.scored import ScoredChunk
from app.domain.text import snippet


@dataclass
class Citation:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    title: str
    page: int
    clause_no: str | None
    excerpt: str
    bbox: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": str(self.chunk_id),
            "document_id": str(self.document_id),
            "title": self.title,
            "page": self.page,
            "clause_no": self.clause_no,
            "excerpt": self.excerpt,
            "bbox": self.bbox,
        }


@dataclass
class ValidatedStatement:
    text: str
    citations: list[Citation] = field(default_factory=list)


def citation_for(chunk: ScoredChunk, excerpt_chars: int = 280) -> Citation:
    return Citation(
        chunk_id=chunk.chunk_id,
        document_id=chunk.document_id,
        title=chunk.title,
        page=chunk.page_start,
        clause_no=chunk.clause_no,
        excerpt=snippet(chunk.content, excerpt_chars),
        bbox=chunk.bbox_json,
    )


def _coerce_ids(raw: Any) -> list[uuid.UUID]:
    if raw is None:
        return []
    values = raw if isinstance(raw, (list, tuple)) else [raw]
    out: list[uuid.UUID] = []
    for value in values:
        try:
            out.append(uuid.UUID(str(value)))
        except (ValueError, AttributeError, TypeError):
            continue
    return out


def validate(
    statements: Iterable[dict[str, Any]], allowed: dict[uuid.UUID, ScoredChunk]
) -> tuple[list[ValidatedStatement], int]:
    kept: list[ValidatedStatement] = []
    dropped = 0

    for statement in statements:
        if not isinstance(statement, dict):
            dropped += 1
            continue
        text = str(statement.get("text") or "").strip()
        ids = _coerce_ids(statement.get("chunk_ids"))
        if not text or not ids:
            dropped += 1
            continue
        if any(chunk_id not in allowed for chunk_id in ids):
            dropped += 1
            continue
        citations = [citation_for(allowed[chunk_id]) for chunk_id in _dedupe(ids)]
        kept.append(ValidatedStatement(text=text, citations=citations))

    return kept, dropped


def _dedupe(ids: list[uuid.UUID]) -> list[uuid.UUID]:
    seen: set[uuid.UUID] = set()
    out: list[uuid.UUID] = []
    for chunk_id in ids:
        if chunk_id not in seen:
            seen.add(chunk_id)
            out.append(chunk_id)
    return out


def flatten(statements: list[ValidatedStatement]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for statement in statements:
        for citation in statement.citations:
            out.append({**citation.to_dict(), "statement": statement.text})
    return out

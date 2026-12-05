"""Variant A — a question naming a clause is answered from that clause, word
for word, even when vector search would rank a different passage higher.

This module is deliberately self-contained: it imports models and the shared
ScoredChunk type, nothing from services or the pipeline. The live-change demo
edits this file only.

Recognised phrasings
--------------------
    "What does clause 13.3 say?"
    "Clause 13.3."
    "cl. 13.3"
    "section 4.12.3 / para 20.1 / article 5"
    "clauses 13.3 to 13.6"      -> expanded to 13.3, 13.4, 13.5, 13.6
    "13.3"                       -> bare number, only when the rest looks like
                                    a lookup ("explain 13.3")
"""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.access import chunk_predicate
from app.domain.scored import RetrievalContext, ScoredChunk
from app.domain.text import clause_sort_key
from app.models.chunk import Chunk
from app.models.document import Document

CLAUSE_REF = re.compile(
    r"\b(?:clause|cl\.?|section|sec\.?|para(?:graph)?\.?|article|art\.?)\s*(?:no\.?\s*)?(\d+(?:\.\d+)*)",
    re.IGNORECASE,
)
RANGE_REF = re.compile(
    r"(\d+(?:\.\d+)+)\s*(?:to|through|thru|and|-|\u2013|\u2014)\s*(\d+(?:\.\d+)+)",
    re.IGNORECASE,
)
BARE_NUMBER = re.compile(r"(?<![\d.])(\d+(?:\.\d+)+)(?![\d.])")
BARE_INTENT = re.compile(
    r"\b(what|explain|read|show|quote|text|say|says|content|mean)\b", re.IGNORECASE
)

MAX_CHUNKS = 12


def expand_range(start: str, end: str) -> list[str]:
    """'13.3'..'13.6' -> ['13.3','13.4','13.5','13.6']; non-siblings unchanged."""
    a, b = start.split("."), end.split(".")
    if a[:-1] != b[:-1]:
        return [start, end]
    try:
        lo, hi = int(a[-1]), int(b[-1])
    except ValueError:
        return [start, end]
    if hi < lo or hi - lo > 20:
        return [start, end]
    prefix = ".".join(a[:-1])
    return [f"{prefix}.{i}" if prefix else str(i) for i in range(lo, hi + 1)]


def detect_clauses(query: str) -> list[str]:
    """Return the clause numbers a question refers to, in order, deduplicated."""
    found: list[str] = [m.group(1) for m in CLAUSE_REF.finditer(query)]

    for match in RANGE_REF.finditer(query):
        for number in expand_range(match.group(1), match.group(2)):
            if number not in found:
                found.append(number)

    if not found and BARE_INTENT.search(query):
        # A bare number counts only when the question asks to look it up:
        # "explain 13.3" is a lookup, "13.3" on its own is not.
        bare = BARE_NUMBER.search(query)
        if bare:
            found.append(bare.group(1))

    seen: set[str] = set()
    ordered: list[str] = []
    for number in found:
        if number not in seen:
            seen.add(number)
            ordered.append(number)
    return ordered


def clause_mentioned_in(query: str, clause_no: str | None) -> bool:
    if not clause_no:
        return False
    return clause_no in detect_clauses(query)


async def exact_lookup(
    session: AsyncSession, ctx: RetrievalContext, clause_nos: list[str]
) -> list[ScoredChunk]:
    """Exact clause lookup inside the allowed set. No fuzzy matching, ever."""
    if not clause_nos:
        return []

    stmt = (
        select(Chunk, Document.title, Document.doc_type, Document.authority)
        .join(Document, Document.id == Chunk.document_id)
        .where(
            Chunk.clause_no.in_(clause_nos),
            Chunk.is_active.is_(True),
            Chunk.effective_date <= ctx.as_on,
            chunk_predicate(ctx.scope),
            Document.current_version_id == Chunk.document_version_id,
        )
        .order_by(Document.authority.asc(), Chunk.clause_no.asc())
        .limit(MAX_CHUNKS)
    )

    rows = (await session.execute(stmt)).all()
    out: list[ScoredChunk] = []
    for chunk, title, doc_type, authority in rows:
        out.append(
            ScoredChunk(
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
                vector_score=None,
                keyword_score=None,
                fused_score=1.0,
                source="exact",
            )
        )
    return out


def finalize(query: str, picked: list[ScoredChunk]) -> list[ScoredChunk]:
    """Order asked-for clauses first, then by clause number. Exact order matters:
    the answer must read in the order the question named them."""
    asked = detect_clauses(query)

    def key(chunk: ScoredChunk) -> tuple[int, tuple[int, ...]]:
        try:
            position = asked.index(chunk.clause_no or "")
        except ValueError:
            position = len(asked)
        return (position, clause_sort_key(chunk.clause_no))

    return sorted(picked, key=key)


def verbatim_text(chunk: ScoredChunk) -> str:
    """The clause exactly as indexed. No paraphrase, no truncation, no rewrite."""
    return chunk.content.strip()


class VariantA:
    code = "A"
    name = "Exact clause, word for word"
    pending = False

    def applies(self, query: str) -> bool:
        return bool(detect_clauses(query))

    async def candidates(
        self, session: AsyncSession, ctx: RetrievalContext
    ) -> list[ScoredChunk]:
        return await exact_lookup(session, ctx, detect_clauses(ctx.query))

    def finalize(self, query: str, picked: list[ScoredChunk]) -> list[ScoredChunk]:
        return finalize(query, picked)

    def answer_verbatim(self) -> bool:
        return True


VARIANT = VariantA()

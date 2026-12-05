"""Clause-aware chunking.

Rules that the tests pin down:
  * a clause number is attached to every chunk that starts one;
  * a table is exactly one chunk and is never split;
  * page numbers survive, and a clause spanning pages keeps both.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.domain.text import estimate_tokens
from app.ingestion.extract import PageBlock

TARGET_TOKENS = 800
MIN_TOKENS_BEFORE_FLUSH = 120


@dataclass
class ChunkDraft:
    page_start: int
    page_end: int
    clause_no: str | None
    chunk_type: str
    content: str
    table_json: dict[str, Any] | None
    bbox_json: dict[str, Any] | None
    token_count: int


def _tokens(blocks: list[PageBlock]) -> int:
    return sum(estimate_tokens(b.text) for b in blocks)


def build_chunks(blocks: list[PageBlock]) -> list[ChunkDraft]:
    drafts: list[ChunkDraft] = []
    buffer: list[PageBlock] = []

    def flush() -> None:
        if not buffer:
            return
        text = "\n\n".join(b.text for b in buffer).strip()
        if text:
            clause = next((b.clause_no for b in buffer if b.clause_no), None)
            drafts.append(
                ChunkDraft(
                    page_start=buffer[0].page,
                    page_end=buffer[-1].page,
                    clause_no=clause,
                    chunk_type="ocr" if all(b.kind == "ocr" for b in buffer) else "text",
                    content=text,
                    table_json=None,
                    bbox_json=buffer[0].bbox,
                    token_count=estimate_tokens(text),
                )
            )
        buffer.clear()

    current_clause: str | None = None

    for block in blocks:
        if not block.text.strip():
            continue

        if block.kind == "table":
            flush()
            current_clause = None
            drafts.append(
                ChunkDraft(
                    page_start=block.page,
                    page_end=block.page,
                    clause_no=block.clause_no,
                    chunk_type="table",
                    content=block.text.strip(),
                    table_json=block.table,
                    bbox_json=block.bbox,
                    token_count=estimate_tokens(block.text),
                )
            )
            continue

        if block.kind == "ocr":
            # A scanned page is its own chunk: it must keep its page number and
            # full-page bbox so the citation can highlight the scanned region.
            flush()
            current_clause = None
            drafts.append(
                ChunkDraft(
                    page_start=block.page,
                    page_end=block.page,
                    clause_no=block.clause_no,
                    chunk_type="ocr",
                    content=block.text.strip(),
                    table_json=None,
                    bbox_json=block.bbox,
                    token_count=estimate_tokens(block.text),
                )
            )
            continue

        if block.clause_no and buffer and block.clause_no != current_clause:
            flush()

        buffer.append(block)
        if block.clause_no:
            current_clause = block.clause_no

        if _tokens(buffer) >= TARGET_TOKENS:
            flush()
            current_clause = None

    flush()
    return drafts

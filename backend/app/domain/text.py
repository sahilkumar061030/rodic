"""Text helpers shared by the chunker, the clause detector and the UI."""

from __future__ import annotations

import re

# A line that *starts* a numbered clause: "4.12.3  Liquidated damages ..."
CLAUSE_LINE = re.compile(r"^\s*(\d+(?:\.\d+)*)\.?\s+\S")
CLAUSE_TOKEN = re.compile(r"^\s*(\d+(?:\.\d+)*)\.?\s*$")
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def detect_clause_number(line: str) -> str | None:
    if not line:
        return None
    m = CLAUSE_LINE.match(line) or CLAUSE_TOKEN.match(line)
    return m.group(1) if m else None


def clause_sort_key(clause_no: str | None) -> tuple[int, ...]:
    if not clause_no:
        return (10**6,)
    parts: list[int] = []
    for part in clause_no.split("."):
        try:
            parts.append(int(part))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def estimate_tokens(text: str) -> int:
    """Model-agnostic proxy: ~4 characters per token."""
    return max(1, len(text) // 4)


def normalize_ws(text: str) -> str:
    return re.sub(r"[ \t]+", " ", text.replace("\r", "")).strip()


def collapse(text: str) -> str:
    return " ".join(text.split())


def split_sentences(text: str) -> list[str]:
    parts = [p.strip() for p in SENTENCE_SPLIT.split(text) if p.strip()]
    return parts or ([text.strip()] if text.strip() else [])


def snippet(text: str, limit: int = 280) -> str:
    flat = collapse(text)
    return flat if len(flat) <= limit else flat[: limit - 1].rstrip() + "\u2026"

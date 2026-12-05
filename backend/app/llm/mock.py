"""Deterministic provider used by tests, CI and the default compose stack.

It is not a toy: it exercises the same prompt, the same JSON-Lines contract and
the same citation validation as a real model, so a green test suite means the
plumbing works. It has no outside knowledge, which is the point.
"""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import AsyncIterator

from app.domain.text import split_sentences
from app.llm.base import LLMProvider
from app.llm.prompt import extract_question, parse_passages

MIN_OVERLAP = 0.5

STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "of", "for", "to", "in", "on",
    "what", "which", "how", "does", "do", "did", "and", "or", "at", "by", "be",
    "shall", "should", "with", "from", "that", "this", "it", "as", "per",
    # question scaffolding: it frames the ask, it is not the topic
    "according", "applies", "apply", "say", "says", "state", "states",
    "document", "documents", "site", "minutes", "mention", "mentions",
}


def _content_words(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z0-9.]+", text.lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 1}


def _overlap(question: str, passage: str) -> float:
    q = _content_words(question)
    if not q:
        return 0.0
    p = _content_words(passage)
    return len(q & p) / len(q)


class MockProvider(LLMProvider):
    name = "mock"

    def __init__(self, model: str = "mock-deterministic") -> None:
        self.model = model

    def build_answer(self, system: str, user: str) -> str:
        passages = parse_passages(user)
        question = extract_question(user)
        if not passages:
            return json.dumps({"op": "done", "not_found": True})

        scored = [
            (
                _overlap(
                    question,
                    (p.get("text") or "") + " " + str(p.get("table") or ""),
                ),
                p,
            )
            for p in passages
        ]
        scored.sort(key=lambda item: item[0], reverse=True)
        best_score, best = scored[0]

        # A topical hit is not an answer: refuse unless the passage really
        # covers the question's content words.
        if best_score < MIN_OVERLAP:
            return json.dumps({"op": "done", "not_found": True})

        lines: list[str] = []
        for sentence in split_sentences(best.get("text") or "")[:2]:
            if not sentence.strip():
                continue
            lines.append(
                json.dumps(
                    {
                        "op": "statement",
                        "text": sentence.strip(),
                        "chunk_ids": [best["chunk_id"]],
                    },
                    ensure_ascii=False,
                )
            )

        if not lines:
            return json.dumps({"op": "done", "not_found": True})

        # second-best passage only when it is genuinely about the question
        if len(scored) > 1 and scored[1][0] >= max(0.5, best_score):
            second = scored[1][1]
            second_sentences = split_sentences(second.get("text") or "")
            if second_sentences:
                lines.append(
                    json.dumps(
                        {
                            "op": "statement",
                            "text": second_sentences[0].strip(),
                            "chunk_ids": [second["chunk_id"]],
                        },
                        ensure_ascii=False,
                    )
                )

        lines.append(json.dumps({"op": "done", "not_found": False}))
        return "\n".join(lines)

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        yield self.build_answer(system, user)


def is_valid_uuid(value: str) -> bool:
    try:
        uuid.UUID(str(value))
        return True
    except (ValueError, TypeError, AttributeError):
        return False

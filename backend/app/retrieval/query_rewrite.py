"""Turn a follow-up into a standalone query.

Deterministic on purpose: a rewrite that needs the LLM cannot be tested without
a key, and a wrong rewrite silently destroys recall.

    "What is the test frequency for WMM layer?"
    + "and for DBM?"
    -> "What is the test frequency for DBM layer?"
"""

from __future__ import annotations

import re

_ENTITY_PATTERNS = (
    re.compile(r"^(?:and|now|so|ok(?:ay)?)[,\s]+(?:what|how)\s+about\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(?:and|same)\s+(?:for|with|in|about|to)\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(?:what about|how about|and)\s+(.+)$", re.IGNORECASE),
)

_SLOT = re.compile(r"(?P<prep>(?:for|of|in|on|with)\s+)(?P<slot>[^?.]+)\??\s*$", re.IGNORECASE)


def extract_followup_entity(question: str) -> str | None:
    text = question.strip()
    for pattern in _ENTITY_PATTERNS:
        match = pattern.match(text)
        if match:
            entity = match.group(1).strip().strip("?.!").strip()
            return entity or None
    return None


def substitute_slot(previous: str, entity: str) -> str:
    """Replace the noun phrase the previous question was about."""
    previous = previous.strip()
    if _SLOT.search(previous):
        return _SLOT.sub(lambda m: f"{m.group('prep')}{entity}?", previous).strip()
    return f"{previous.rstrip('?.')} for {entity}?"


def rewrite(question: str, prior_user_questions: list[str]) -> str:
    if not prior_user_questions:
        return question.strip()
    entity = extract_followup_entity(question)
    if entity is None:
        return question.strip()
    return substitute_slot(prior_user_questions[-1], entity)

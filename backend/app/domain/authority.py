from __future__ import annotations

from app.models.document import AUTHORITY


def authority_for(doc_type: str) -> int:
    """Lower number = higher authority. Kept out of the controllers."""
    return AUTHORITY.get(doc_type, 99)


def ranks_above(a_doc_type: str, b_doc_type: str) -> bool:
    return authority_for(a_doc_type) < authority_for(b_doc_type)


def same_rank(a_doc_type: str, b_doc_type: str) -> bool:
    return authority_for(a_doc_type) == authority_for(b_doc_type)

"""R4: the model proposes chunk ids; the server decides what may be shown."""

from __future__ import annotations

import uuid
from datetime import date

from app.domain.scored import ScoredChunk
from app.services.citations import validate


def chunk(title: str = "Spec") -> ScoredChunk:
    return ScoredChunk(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        title=title,
        doc_type="specification",
        page_start=118,
        page_end=118,
        clause_no="8.4.2",
        chunk_type="text",
        content="The DBM layer shall be compacted to a minimum of 97% of MDD.",
        effective_date=date(2024, 2, 1),
        bbox_json={"page": 118, "rotate": 0, "w": 595, "h": 842, "rects": [[1, 2, 3, 4]]},
    )


def test_valid_statement_is_kept_with_db_rendered_citation():
    allowed_chunk = chunk()
    allowed = {allowed_chunk.chunk_id: allowed_chunk}

    kept, dropped = validate(
        [
            {
                "op": "statement",
                "text": "Compaction is 97%.",
                "chunk_ids": [str(allowed_chunk.chunk_id)],
            }
        ],
        allowed,
    )
    assert dropped == 0
    assert len(kept) == 1
    citation = kept[0].citations[0]
    assert citation.title == "Spec"
    assert citation.page == 118
    assert citation.clause_no == "8.4.2"
    assert citation.bbox is not None


def test_fabricated_chunk_id_is_dropped():
    allowed = {c.chunk_id: c for c in [chunk()]}
    kept, dropped = validate(
        [{"op": "statement", "text": "Invented.", "chunk_ids": [str(uuid.uuid4())]}], allowed
    )
    assert kept == []
    assert dropped == 1


def test_statement_without_citations_is_dropped():
    allowed = {c.chunk_id: c for c in [chunk()]}
    kept, dropped = validate(
        [{"op": "statement", "text": "No citation.", "chunk_ids": []}], allowed
    )
    assert kept == []
    assert dropped == 1


def test_malformed_ids_count_as_dropped():
    allowed = {c.chunk_id: c for c in [chunk()]}
    kept, dropped = validate(
        [{"op": "statement", "text": "Bad id.", "chunk_ids": ["not-a-uuid"]}], allowed
    )
    assert kept == []
    assert dropped == 1


def test_partially_valid_statement_is_dropped_entirely():
    good = chunk()
    allowed = {good.chunk_id: good}
    kept, dropped = validate(
        [
            {
                "op": "statement",
                "text": "Mixed citations.",
                "chunk_ids": [str(good.chunk_id), str(uuid.uuid4())],
            }
        ],
        allowed,
    )
    assert kept == []
    assert dropped == 1


def test_chunk_outside_the_authorised_set_is_dropped():
    visible = chunk("Spec")
    other_package = chunk("Package 2 Minutes")
    allowed = {visible.chunk_id: visible}  # other_package was never retrieved

    kept, dropped = validate(
        [
            {
                "op": "statement",
                "text": "Leaked passage.",
                "chunk_ids": [str(other_package.chunk_id)],
            }
        ],
        allowed,
    )
    assert kept == []
    assert dropped == 1

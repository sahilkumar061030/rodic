"""Variant A: a named clause is answered exactly, never paraphrased."""

from __future__ import annotations

from app.core.clock import FixedClock
from app.domain.access import scope_for
from app.domain.scored import RetrievalContext
from app.domain.variants.registry import get_variant
from app.domain.variants.variant_a import (
    detect_clauses,
    exact_lookup,
    expand_range,
    finalize,
    verbatim_text,
)
from app.retrieval.pipeline import retrieve
from tests.factories import TODAY, make_chunk, make_document, make_user


def test_detect_clause_phrasings():
    assert detect_clauses("What does clause 13.3 say?") == ["13.3"]
    assert detect_clauses("Clause 13.3.") == ["13.3"]
    assert detect_clauses("cl. 13.3") == ["13.3"]
    assert detect_clauses("section 4.12.3 please") == ["4.12.3"]
    assert detect_clauses("para 20.1") == ["20.1"]
    assert detect_clauses("13.3") == []  # a bare number alone is not enough
    assert detect_clauses("explain 13.3") == ["13.3"]


def test_detect_clause_range_expands_in_order():
    assert detect_clauses("clauses 13.3 to 13.6") == ["13.3", "13.4", "13.5", "13.6"]
    assert expand_range("13.3", "13.6") == ["13.3", "13.4", "13.5", "13.6"]
    assert expand_range("4.1", "9.2") == ["4.1", "9.2"]  # not siblings


def test_unrelated_question_has_no_clause():
    assert detect_clauses("What is the test frequency for DBM density?") == []


async def test_exact_lookup_returns_the_clause_verbatim(session):
    user = await make_user(session, "ho@demo.com", "head_office")
    document = await make_document(session, title="Contract Conditions", doc_type="contract")

    target = "The Engineer shall give his decision in writing within 28 days."
    await make_chunk(session, document, target, page=42, clause_no="13.3")

    # a decoy chunk that shares every keyword but is a different clause
    await make_chunk(
        session,
        document,
        "The Engineer shall give his decision in writing within 28 days of the claim "
        "and shall state the reasons for the decision in the covering letter.",
        page=7,
        clause_no="13.4",
    )
    await session.commit()

    ctx = RetrievalContext(
        query="What does clause 13.3 say?",
        scope=await scope_for(session, user),
        as_on=TODAY,
        top_k=5,
        min_cosine=0.0,
    )
    chunks = await exact_lookup(session, ctx, ["13.3"])
    assert len(chunks) == 1
    assert chunks[0].clause_no == "13.3"
    assert chunks[0].source == "exact"
    assert verbatim_text(chunks[0]) == target


async def test_pipeline_short_circuits_to_exact_when_a_clause_is_named(session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "min_cosine", 0.0)

    user = await make_user(session, "ho@demo.com", "head_office")
    document = await make_document(session, title="Contract Conditions", doc_type="contract")
    await make_chunk(
        session,
        document,
        "The Contractor shall give notice of dispute within 28 days.",
        page=55,
        clause_no="20.1",
    )
    await session.commit()

    ctx = RetrievalContext(
        query="What does clause 20.1 say?",
        scope=await scope_for(session, user),
        as_on=TODAY,
        top_k=5,
        min_cosine=0.0,
    )
    result = await retrieve(session, ctx, get_variant("A"))
    assert result.exact_hit is True
    assert result.exact_clauses == ["20.1"]
    assert len(result.chunks) == 1
    assert result.chunks[0].clause_no == "20.1"


async def test_missing_clause_falls_through_to_hybrid(session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "min_cosine", 0.0)

    user = await make_user(session, "ho@demo.com", "head_office")
    document = await make_document(session, title="Spec", doc_type="specification")
    await make_chunk(session, document, "DBM compaction shall be 98% of MDD.", page=3)
    await session.commit()

    ctx = RetrievalContext(
        query="What does clause 99.9 say?",
        scope=await scope_for(session, user),
        as_on=TODAY,
        top_k=5,
        min_cosine=0.0,
    )
    result = await retrieve(session, ctx, get_variant("A"))
    assert result.exact_hit is False


def test_finalize_keeps_the_asked_order():
    from datetime import date

    from app.domain.scored import ScoredChunk

    def chunk(clause: str):
        return ScoredChunk(
            chunk_id=__import__("uuid").uuid4(),
            document_id=__import__("uuid").uuid4(),
            title="t",
            doc_type="contract",
            page_start=1,
            page_end=1,
            clause_no=clause,
            chunk_type="text",
            content="x",
            effective_date=date(2024, 1, 1),
        )

    ordered = finalize("Compare clauses 20.1 and 4.2", [chunk("4.2"), chunk("20.1")])
    assert [c.clause_no for c in ordered] == ["20.1", "4.2"]


def test_clock_is_injectable():
    clock = FixedClock(TODAY)
    assert clock.today() == TODAY

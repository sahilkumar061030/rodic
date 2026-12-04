"""R6: the latest rule in force wins, and a chain of amendments resolves."""

from __future__ import annotations

from datetime import date

from app.domain.access import scope_for
from app.domain.scored import ScoredChunk
from app.models.amendment import Amendment
from app.retrieval.amendments import resolve_for_chunks
from tests.factories import TODAY, make_chunk, make_document, make_user


def as_scored(document, chunk) -> ScoredChunk:
    return ScoredChunk(
        chunk_id=chunk.id,
        document_id=document.id,
        title=document.title,
        doc_type=document.doc_type,
        page_start=chunk.page_start,
        page_end=chunk.page_end,
        clause_no=chunk.clause_no,
        chunk_type=chunk.chunk_type,
        content=chunk.content,
        effective_date=chunk.effective_date,
        authority=document.authority,
        bbox_json=chunk.bbox_json,
    )


async def _setup(session):
    user = await make_user(session, "ho@demo.com", "head_office")
    spec = await make_document(session, title="Technical Specification")
    chunk = await make_chunk(
        session,
        spec,
        "The DBM layer shall be compacted to a minimum of 98% of the maximum dry density.",
        page=118,
        clause_no="8.4.2",
    )

    circular = await make_document(
        session,
        title="Circular C-01/2025",
        doc_type="circular",
        effective_date=date(2025, 6, 1),
    )
    circular_chunk = await make_chunk(
        session,
        circular,
        "The DBM layer shall be compacted to a minimum of 97% of the maximum dry density.",
        page=2,
        clause_no="1",
    )

    first = Amendment(
        circular_document_id=circular.id,
        target_document_id=spec.id,
        target_clause_no="8.4.2",
        change_type="modify",
        effective_date=date(2025, 6, 1),
        change_summary="DBM compaction reduced from 98% to 97%",
        old_text="98%",
        new_text="97%",
        circular_chunk_id=circular_chunk.id,
    )
    session.add(first)
    await session.commit()

    return user, spec, chunk, circular, circular_chunk, first


async def test_amendment_is_ignored_before_it_takes_effect(session):
    user, spec, chunk, *_ = await _setup(session)
    scope = await scope_for(session, user)

    resolutions = await resolve_for_chunks(
        session, [as_scored(spec, chunk)], scope, date(2025, 5, 31)
    )
    assert resolutions == []


async def test_amendment_applies_from_its_effective_date(session):
    user, spec, chunk, circular, circular_chunk, _ = await _setup(session)
    scope = await scope_for(session, user)

    resolutions = await resolve_for_chunks(
        session, [as_scored(spec, chunk)], scope, date(2025, 6, 1)
    )
    assert len(resolutions) == 1
    resolution = resolutions[0]
    assert resolution.target_clause_no == "8.4.2"
    assert resolution.new_text == "97%"
    assert resolution.circular_title == "Circular C-01/2025"
    assert resolution.circular_chunk_id == circular_chunk.id
    assert resolution.circular_page == 2


async def test_chain_resolves_to_the_newest_change(session):
    user, spec, chunk, circular, circular_chunk, first = await _setup(session)

    later = await make_document(
        session,
        title="Circular C-06/2025",
        doc_type="circular",
        effective_date=date(2025, 11, 1),
    )
    later_chunk = await make_chunk(
        session, later, "The cap shall not exceed 8% of the contract value.", page=1
    )
    second = Amendment(
        circular_document_id=later.id,
        target_document_id=spec.id,
        target_clause_no="8.4.2",
        change_type="modify",
        effective_date=date(2025, 11, 1),
        change_summary="cap reduced to 8%",
        old_text="10%",
        new_text="8%",
        circular_chunk_id=later_chunk.id,
    )
    session.add(second)
    await session.flush()
    first.superseded_by = second.id
    await session.commit()

    scope = await scope_for(session, user)

    before = await resolve_for_chunks(
        session, [as_scored(spec, chunk)], scope, date(2025, 8, 1)
    )
    assert [r.new_text for r in before] == ["97%"]

    after = await resolve_for_chunks(
        session, [as_scored(spec, chunk)], scope, date(2025, 12, 1)
    )
    assert len(after) == 1
    assert after[0].new_text == "8%"
    assert after[0].circular_title == "Circular C-06/2025"


async def test_clause_without_amendment_resolves_to_nothing(session):
    user = await make_user(session, "ho@demo.com", "head_office")
    spec = await make_document(session, title="Technical Specification")
    chunk = await make_chunk(session, spec, "Plain clause text.", page=1, clause_no="1.1")
    await session.commit()

    scope = await scope_for(session, user)
    assert await resolve_for_chunks(session, [as_scored(spec, chunk)], scope, TODAY) == []

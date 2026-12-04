"""R5: no guessing. The sentence is fixed and the closest passages are shown."""

from __future__ import annotations

from app.core.clock import FixedClock
from app.core.config import settings
from app.schemas.chat import ChatRequest
from app.services.chat_service import answer_stream
from tests.factories import TODAY, make_chunk, make_document, make_user


async def _ask(session, user, question: str):
    events: list[tuple[str, dict]] = []
    async for event, data in answer_stream(
        session, user, ChatRequest(question=question), FixedClock(TODAY)
    ):
        events.append((event, data))
    return events


async def test_below_threshold_returns_the_exact_sentence(session, monkeypatch):
    monkeypatch.setattr(settings, "min_cosine", 0.99)
    monkeypatch.setattr(settings, "not_found_min_latency_ms", 0)

    user = await make_user(session, "ho@demo.com", "head_office")
    document = await make_document(session, title="Technical Specification")
    await make_chunk(session, document, "The DBM layer shall be compacted to 98% of MDD.", page=3)
    await session.commit()

    events = await _ask(session, user, "What compaction is required for the DBM layer?")

    not_found = [data for event, data in events if event == "not_found"]
    assert not_found, "expected a not_found event"
    assert not_found[0]["message"] == "I could not find this in the documents."
    assert not [event for event, _ in events if event == "statement"]
    assert not_found[0]["closest"], "closest passages must still be offered"


async def test_empty_corpus_returns_the_exact_sentence(session, monkeypatch):
    monkeypatch.setattr(settings, "not_found_min_latency_ms", 0)
    user = await make_user(session, "ho@demo.com", "head_office")
    await session.commit()

    events = await _ask(session, user, "What is the liquidated damages rate?")
    not_found = [data for event, data in events if event == "not_found"]
    assert not_found[0]["message"] == "I could not find this in the documents."
    assert not_found[0]["closest"] == []


async def test_model_refusal_is_honoured(session, monkeypatch):
    """A retrieval hit is not an answer: if the model says not_found, we say it."""
    monkeypatch.setattr(settings, "min_cosine", 0.0)
    monkeypatch.setattr(settings, "not_found_min_latency_ms", 0)

    user = await make_user(session, "ho@demo.com", "head_office")
    document = await make_document(session, title="Safety Manual")
    await make_chunk(
        session,
        document,
        "Helmets and reflective jackets shall be worn by all personnel on site.",
        page=4,
    )
    await session.commit()

    events = await _ask(session, user, "What is the warranty period for the toll plaza software?")
    not_found = [data for event, data in events if event == "not_found"]
    assert not_found
    assert not_found[0]["message"] == "I could not find this in the documents."

"""The chat use-case.

retrieve -> gate -> generate -> validate -> stream -> persist.

Everything the client is shown comes from this generator: the model only ever
contributes statement text, never a title, page or clause.
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import Clock
from app.core.config import settings
from app.core.errors import NotFound
from app.core.logging import get_logger
from app.domain.access import scope_for
from app.domain.scored import RetrievalContext, RetrievalResult, ScoredChunk
from app.domain.text import estimate_tokens, snippet
from app.domain.variants.registry import get_variant
from app.llm.base import LLMError, LLMProvider
from app.llm.factory import get_provider
from app.llm.mock import MockProvider
from app.llm.pricing import estimate_cost_micro_usd
from app.llm.prompt import build_system_prompt, build_user_prompt
from app.models.conversation import Conversation, Message
from app.models.user import User
from app.retrieval.amendments import resolve_for_chunks  # noqa: F401 - re-exported for tests
from app.retrieval.hybrid import load_chunks
from app.retrieval.pipeline import retrieve
from app.retrieval.query_rewrite import rewrite
from app.schemas.chat import ChatRequest
from app.services.citations import ValidatedStatement, citation_for, flatten, validate

log = get_logger(__name__)

Event = tuple[str, dict[str, Any]]
HISTORY_LIMIT = 8


def _article(chunk: ScoredChunk) -> dict[str, Any]:
    return {
        "chunk_id": str(chunk.chunk_id),
        "document_id": str(chunk.document_id),
        "title": chunk.title,
        "page": chunk.page_start,
        "page_end": chunk.page_end,
        "clause_no": chunk.clause_no,
        "excerpt": snippet(chunk.content, 320),
        "chunk_type": chunk.chunk_type,
        "bbox": chunk.bbox_json,
        "score": chunk.vector_score,
    }


def _statement_event(index: int, statement: ValidatedStatement) -> dict[str, Any]:
    return {
        "index": index,
        "text": statement.text,
        "citations": [c.to_dict() for c in statement.citations],
    }


async def _get_or_create_conversation(
    session: AsyncSession, user: User, request: ChatRequest
) -> Conversation:
    if request.conversation_id:
        try:
            conversation_id = uuid.UUID(request.conversation_id)
        except ValueError as exc:
            raise NotFound("Conversation not found") from exc
        conversation = await session.get(Conversation, conversation_id)
        if conversation is None or conversation.user_id != user.id:
            raise NotFound("Conversation not found")
        if request.as_on is not None:
            conversation.as_on = request.as_on
            await session.commit()
        return conversation

    conversation = Conversation(
        user_id=user.id,
        title=request.question[:120],
        as_on=request.as_on,
    )
    session.add(conversation)
    await session.commit()
    return conversation


async def _history(session: AsyncSession, conversation_id: uuid.UUID) -> list[Message]:
    rows = (
        await session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(HISTORY_LIMIT)
        )
    ).all()
    return list(reversed(rows))


async def _augment_with_circulars(
    session: AsyncSession, ctx: RetrievalContext, result: RetrievalResult
) -> None:
    """The amending circular is a different document, so its chunk is not in the
    retrieved set. Load it through the same ACL and authorise it explicitly."""
    missing = [
        a.circular_chunk_id
        for a in result.amendments
        if a.circular_chunk_id and a.circular_chunk_id not in result.allowed_ids
    ]
    if not missing:
        return
    loaded = await load_chunks(session, ctx, missing)
    if not loaded:
        return
    result.chunks.extend(loaded.values())
    result.allowed_ids = result.allowed_ids | frozenset(loaded.keys())


def _amendment_statements(result: RetrievalResult) -> list[ValidatedStatement]:
    out: list[ValidatedStatement] = []
    by_clause = {c.clause_no: c for c in result.chunks if c.clause_no}
    by_id = {c.chunk_id: c for c in result.chunks}

    for amendment in result.amendments:
        target = by_clause.get(amendment.target_clause_no)
        citations = []
        if target is not None:
            citations.append(citation_for(target))

        circular = by_id.get(amendment.circular_chunk_id) if amendment.circular_chunk_id else None
        if circular is not None:
            citations.append(citation_for(circular))

        if not citations:
            continue

        if amendment.old_text and amendment.new_text:
            detail = f'changed from "{amendment.old_text}" to "{amendment.new_text}"'
        else:
            detail = amendment.summary or "amended"

        out.append(
            ValidatedStatement(
                text=(
                    f"Clause {amendment.target_clause_no} was amended by "
                    f"{amendment.circular_title} with effect from "
                    f"{amendment.effective_date.isoformat()}: {detail}."
                ),
                citations=citations,
            )
        )

        if amendment.new_text:
            out.append(
                ValidatedStatement(
                    text=f"The rule now in force: {amendment.new_text}",
                    citations=citations,
                )
            )
    return out


def _verbatim_statements(result: RetrievalResult) -> list[ValidatedStatement]:
    return [
        ValidatedStatement(text=chunk.content.strip(), citations=[citation_for(chunk)])
        for chunk in result.chunks
    ]


def _parse_line(raw: str) -> dict[str, Any] | None:
    line = raw.strip().strip(",")
    if not line or not line.startswith("{"):
        return None
    try:
        parsed = json.loads(line)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


async def _stream_answer(
    session: AsyncSession,
    ctx: RetrievalContext,
    result: RetrievalResult,
    provider: LLMProvider,
) -> AsyncIterator[Event]:
    """Yield validated statements as the model produces them."""
    allowed = {chunk.chunk_id: chunk for chunk in result.chunks}
    system = build_system_prompt()
    user_prompt = build_user_prompt(ctx.query, result.chunks)

    buffer = ""
    index = 0
    dropped = 0
    not_found = False
    texts: list[str] = []
    statements_seen = 0

    async def consume(lines: list[str]) -> AsyncIterator[Event]:
        nonlocal index, dropped, not_found, statements_seen
        for raw in lines:
            parsed = _parse_line(raw)
            if parsed is None:
                continue
            if parsed.get("op") == "done":
                not_found = bool(parsed.get("not_found"))
                continue
            if parsed.get("op") != "statement":
                continue
            statements_seen += 1
            kept, dropped_here = validate([parsed], allowed)
            dropped += dropped_here
            for statement in kept:
                texts.append(statement.text)
                yield ("statement", _statement_event(index, statement))
                for citation in statement.citations:
                    yield ("citation", citation.to_dict())
                index += 1

    try:
        async for delta in provider.stream(system, user_prompt):
            buffer += delta
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                async for event in consume([line]):
                    yield event
        if buffer.strip():
            async for event in consume([buffer]):
                yield event
    except LLMError as exc:
        log.warning("llm_failed_falling_back", error=str(exc))
        provider.degraded = True
        fallback = MockProvider()
        output = await fallback.complete(system, user_prompt)
        async for event in consume(output.splitlines()):
            yield event
        if not texts:
            not_found = True

    # A model that said not_found after emitting nothing is a real not-found.
    if statements_seen == 0:
        not_found = True

    yield ("__summary", {
        "texts": texts,
        "dropped": dropped,
        "not_found": not_found,
        "provider": provider.name,
        "model": provider.model,
        "degraded": provider.degraded,
        "next_index": index,
    })


async def answer_stream(
    session: AsyncSession,
    user: User,
    request: ChatRequest,
    clock: Clock,
) -> AsyncIterator[Event]:
    started = time.perf_counter()

    conversation = await _get_or_create_conversation(session, user, request)
    as_on = request.as_on or conversation.as_on or clock.today()

    history = await _history(session, conversation.id)
    prior_questions = [m.content for m in history if m.role == "user"]
    standalone = rewrite(request.question, prior_questions)

    session.add(
        Message(conversation_id=conversation.id, role="user", content=request.question)
    )
    assistant = Message(conversation_id=conversation.id, role="assistant", content="")
    session.add(assistant)
    await session.commit()

    scope = await scope_for(session, user)
    ctx = RetrievalContext(
        query=standalone,
        scope=scope,
        as_on=as_on,
        top_k=settings.retrieval_top_k,
        min_cosine=settings.min_cosine,
    )
    variant = get_variant()
    provider = get_provider()

    yield (
        "meta",
        {
            "conversation_id": str(conversation.id),
            "message_id": str(assistant.id),
            "as_on": as_on.isoformat(),
            "variant": variant.code,
            "provider": provider.name,
            "model": provider.model,
            "rewritten_query": standalone,
        },
    )

    try:
        result = await retrieve(session, ctx, variant)
    except Exception as exc:  # noqa: BLE001 - surface a clean SSE error
        log.error("retrieval_failed", error=str(exc))
        yield ("error", {"code": "retrieval_failed", "message": "Retrieval failed."})
        assistant.content = "Retrieval failed."
        await session.commit()
        return

    await _augment_with_circulars(session, ctx, result)

    for amendment in result.amendments:
        yield (
            "amendment",
            {
                "target_clause_no": amendment.target_clause_no,
                "change_type": amendment.change_type,
                "circular_title": amendment.circular_title,
                "circular_document_id": str(amendment.circular_id),
                "circular_page": amendment.circular_page,
                "effective_date": amendment.effective_date.isoformat(),
                "old_text": amendment.old_text,
                "new_text": amendment.new_text,
                "summary": amendment.summary,
            },
        )

    statements: list[ValidatedStatement] = []
    dropped = 0
    not_found = False
    degraded = provider.degraded

    if result.below_threshold or not result.chunks:
        not_found = True
        target_ms = settings.not_found_min_latency_ms
        elapsed_ms = (time.perf_counter() - started) * 1000
        if elapsed_ms < target_ms:
            await asyncio.sleep((target_ms - elapsed_ms) / 1000)
        yield (
            "not_found",
            {
                "message": settings.not_found_message,
                "closest": [_article(chunk) for chunk in result.chunks[:3]],
            },
        )
        answer_text = settings.not_found_message
    elif result.exact_hit and variant.answer_verbatim():
        # Variant A: the clause is quoted, never paraphrased.
        statements = _amendment_statements(result) + _verbatim_statements(result)
        for index, statement in enumerate(statements):
            yield ("statement", _statement_event(index, statement))
            for citation in statement.citations:
                yield ("citation", citation.to_dict())
        answer_text = " ".join(s.text for s in statements)
    else:
        texts: list[str] = []
        next_index = 0
        async for event, payload in _stream_answer(session, ctx, result, provider):
            if event == "__summary":
                texts = payload["texts"]
                dropped = payload["dropped"]
                not_found = payload["not_found"]
                degraded = degraded or payload["degraded"]
                next_index = payload["next_index"]
                continue
            yield (event, payload)

        if not texts:
            # The model found nothing in the allowed passages. An amendment
            # banner must not turn that into an answer: it answers a different
            # clause than the one that was asked about.
            not_found = True
            statements = []
            yield (
                "not_found",
                {
                    "message": settings.not_found_message,
                    "closest": [_article(chunk) for chunk in result.chunks[:3]],
                },
            )
            answer_text = settings.not_found_message
        else:
            # the amendment block is server-built, so it is always correctly cited
            for amendment_statement in _amendment_statements(result):
                yield ("statement", _statement_event(next_index, amendment_statement))
                for citation in amendment_statement.citations:
                    yield ("citation", citation.to_dict())
                texts.append(amendment_statement.text)
                next_index += 1

            statements = [ValidatedStatement(text=text) for text in texts]
            answer_text = " ".join(texts)

    latency_ms = int((time.perf_counter() - started) * 1000)
    tokens_in = estimate_tokens(build_system_prompt()) + estimate_tokens(ctx.query) + sum(
        estimate_tokens(c.content) for c in result.chunks
    )
    tokens_out = estimate_tokens(answer_text)
    cost = estimate_cost_micro_usd(provider.model, tokens_in, tokens_out)

    assistant.content = answer_text
    assistant.citations_json = _citations_from_events(result, statements)
    assistant.retrieved_ids = list(result.allowed_ids)[:100]
    assistant.latency_ms = latency_ms
    assistant.tokens_in = tokens_in
    assistant.tokens_out = tokens_out
    assistant.cost_micro_usd = cost
    assistant.dropped_statements = dropped
    assistant.not_found = not_found
    assistant.degraded = degraded
    await session.commit()

    log.info(
        "answer",
        message_id=str(assistant.id),
        latency_ms=latency_ms,
        not_found=not_found,
        dropped=dropped,
        degraded=degraded,
        chunks=len(result.chunks),
    )

    yield (
        "done",
        {
            "latency_ms": latency_ms,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "cost_usd": round(cost / 1_000_000, 6),
            "dropped_statements": dropped,
            "not_found": not_found,
            "degraded": degraded,
        },
    )


def _citations_from_events(
    result: RetrievalResult, statements: list[ValidatedStatement]
) -> list[dict[str, Any]]:
    """Persist the citations the user actually saw, re-rendered from DB rows."""
    by_text = {c.content.strip(): c for c in result.chunks}
    out: list[dict[str, Any]] = []
    for statement in statements:
        if statement.citations:
            out.extend({**c.to_dict(), "statement": statement.text} for c in statement.citations)
            continue
        chunk = by_text.get(statement.text.strip())
        if chunk is not None:
            out.append({**citation_for(chunk).to_dict(), "statement": statement.text})
    return out


__all__ = ["answer_stream", "flatten"]

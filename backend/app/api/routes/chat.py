# NOTE: no `from __future__ import annotations` here. slowapi wraps this handler,
# and FastAPI resolves parameter annotations in the wrapper's module globals; a
# postponed annotation would stay an unresolved ForwardRef and the body model
# would be read as a query parameter (HTTP 422 "Request validation failed").
import json
import uuid

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.clock import get_clock
from app.core.config import settings
from app.core.db import SessionLocal, get_session
from app.core.errors import NotFound
from app.core.ratelimit import limiter
from app.models.conversation import Conversation, Message
from app.models.user import User
from app.schemas.chat import ChatRequest, ConversationOut, MessageOut
from app.services.chat_service import answer_stream

router = APIRouter()

SSE_HEADERS = {
    "Cache-Control": "no-cache, no-transform",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


@router.post("/chat/stream")
@limiter.limit(settings.chat_rate_limit)
async def chat_stream(
    request: Request,
    payload: ChatRequest,
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    """SSE. Each event carries validated data only; citations are DB-rendered."""

    async def events():
        async with SessionLocal() as session:
            fresh = await session.get(User, user.id)
            if fresh is None:
                yield 'event: error\ndata: {"code":"unauthorized","message":"Session expired"}\n\n'
                return
            async for event, data in answer_stream(session, fresh, payload, get_clock()):
                body = json.dumps(data, ensure_ascii=False, default=str)
                yield f"event: {event}\ndata: {body}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers=SSE_HEADERS)


@router.get("/conversations/{conversation_id}", response_model=ConversationOut)
async def get_conversation(
    conversation_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ConversationOut:
    conversation = await session.get(Conversation, conversation_id)
    if conversation is None or conversation.user_id != user.id:
        raise NotFound("Conversation not found")

    rows = (
        await session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )
    ).all()

    return ConversationOut(
        id=str(conversation.id),
        title=conversation.title,
        as_on=conversation.as_on,
        messages=[
            MessageOut(
                id=str(m.id),
                role=m.role,
                content=m.content,
                citations=m.citations_json or [],
                not_found=m.not_found,
                dropped_statements=m.dropped_statements,
                created_at=m.created_at,
            )
            for m in rows
        ],
    )

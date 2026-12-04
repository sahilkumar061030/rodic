from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFound
from app.models.conversation import Feedback, Message
from app.models.user import User
from app.schemas.chat import FeedbackOut


async def create_feedback(
    session: AsyncSession,
    user: User,
    message_id: uuid.UUID,
    rating: str,
    comment: str | None,
) -> Feedback:
    message = await session.get(Message, message_id)
    if message is None or message.role != "assistant":
        raise NotFound("Answer not found")
    feedback = Feedback(
        message_id=message_id,
        user_id=user.id,
        rating=rating,
        comment=(comment or "").strip() or None,
    )
    session.add(feedback)
    await session.commit()
    return feedback


async def list_feedback(
    session: AsyncSession,
    *,
    rating: str | None = None,
    since: date | None = None,
    limit: int = 100,
) -> list[FeedbackOut]:
    stmt = (
        select(Feedback, User.email, User.name, Message.content)
        .join(User, User.id == Feedback.user_id)
        .join(Message, Message.id == Feedback.message_id)
        .order_by(Feedback.created_at.desc())
        .limit(limit)
    )
    if rating:
        stmt = stmt.where(Feedback.rating == rating)
    if since is not None:
        stmt = stmt.where(func.date(Feedback.created_at) >= since)

    rows = (await session.execute(stmt)).all()
    out: list[FeedbackOut] = []
    for feedback, email, name, content in rows:
        out.append(
            FeedbackOut(
                id=str(feedback.id),
                message_id=str(feedback.message_id),
                user_email=email,
                user_name=name,
                rating=feedback.rating,
                comment=feedback.comment,
                answer_preview=(content or "")[:240],
                created_at=feedback.created_at,
            )
        )
    return out


async def summary(session: AsyncSession) -> dict[str, int]:
    rows = (
        await session.execute(
            select(Feedback.rating, func.count(Feedback.id)).group_by(Feedback.rating)
        )
    ).all()
    counts = {rating: int(count) for rating, count in rows}
    return {"up": counts.get("up", 0), "down": counts.get("down", 0)}

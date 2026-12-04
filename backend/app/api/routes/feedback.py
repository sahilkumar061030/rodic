from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_session
from app.models.user import User
from app.schemas.chat import FeedbackIn
from app.services import feedback_service

router = APIRouter()


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_feedback(
    payload: FeedbackIn,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    feedback = await feedback_service.create_feedback(
        session, user, uuid.UUID(payload.message_id), payload.rating, payload.comment
    )
    return {"id": str(feedback.id), "status": "recorded"}

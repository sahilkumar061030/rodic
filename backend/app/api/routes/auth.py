from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_session
from app.models.user import User
from app.schemas.auth import LoginRequest, MeOut, TokenOut
from app.services import auth_service

router = APIRouter()


@router.post("/login", response_model=TokenOut)
async def login(
    payload: LoginRequest, session: AsyncSession = Depends(get_session)
) -> TokenOut:
    return await auth_service.login(session, payload.email, payload.password)


@router.get("/me", response_model=MeOut)
async def me(
    user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session)
) -> MeOut:
    return await auth_service.me_payload(session, user)

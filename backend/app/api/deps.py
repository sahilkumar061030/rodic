from __future__ import annotations

import uuid
from collections.abc import Callable

from fastapi import Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.errors import Forbidden, Unauthorized
from app.core.security import decode_token
from app.models.user import Role, User


async def get_current_user(
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_session),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise Unauthorized("Missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    claims = decode_token(token)
    subject = claims.get("sub")
    try:
        user_id = uuid.UUID(str(subject))
    except (ValueError, TypeError) as exc:
        raise Unauthorized("Token subject is invalid") from exc

    user = await session.get(User, user_id)
    if user is None:
        raise Unauthorized("User no longer exists")
    return user


def require_roles(*roles: str) -> Callable:
    async def _dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise Forbidden(f"This action requires role: {', '.join(sorted(roles))}")
        return user

    return _dependency


get_admin = require_roles(Role.admin.value)
get_any_staff = require_roles(
    Role.admin.value, Role.head_office.value, Role.engineer.value
)


async def get_scope_user(user: User = Depends(get_current_user)) -> User:
    return user


async def get_user_for_file(
    authorization: str | None = Header(default=None),
    token: str | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
) -> User:
    """pdf.js cannot set headers, so the file route also accepts ?token=.

    Access is still checked afterwards; the token only identifies the caller.
    """
    raw = token
    if authorization and authorization.lower().startswith("bearer "):
        raw = authorization.split(" ", 1)[1].strip()
    if not raw:
        raise Unauthorized("Missing bearer token")

    claims = decode_token(raw)
    try:
        user_id = uuid.UUID(str(claims.get("sub")))
    except (ValueError, TypeError) as exc:
        raise Unauthorized("Token subject is invalid") from exc
    user = await session.get(User, user_id)
    if user is None:
        raise Unauthorized("User no longer exists")
    return user

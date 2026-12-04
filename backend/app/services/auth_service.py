from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import Unauthorized
from app.core.security import create_access_token, verify_password
from app.models.user import Package, User, UserPackage
from app.schemas.auth import MeOut, TokenOut


async def package_codes(session: AsyncSession, user_id) -> list[str]:
    rows = await session.execute(
        select(Package.code)
        .join(UserPackage, UserPackage.package_id == Package.id)
        .where(UserPackage.user_id == user_id)
        .order_by(Package.code)
    )
    return [row[0] for row in rows.all()]


async def me_payload(session: AsyncSession, user: User) -> MeOut:
    return MeOut(
        id=str(user.id),
        email=user.email,
        name=user.name,
        role=user.role,
        packages=await package_codes(session, user.id),
    )


async def login(session: AsyncSession, email: str, password: str) -> TokenOut:
    user = await session.scalar(select(User).where(User.email == email.lower()))
    if user is None or not verify_password(password, user.password_hash):
        # Same message either way: do not reveal which accounts exist.
        raise Unauthorized("Email or password is incorrect")

    token = create_access_token(subject=str(user.id), role=user.role, name=user.name)
    from app.core.config import settings

    return TokenOut(
        access_token=token,
        expires_in=settings.jwt_expire_minutes * 60,
        user=await me_payload(session, user),
    )

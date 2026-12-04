"""The access predicate. Built once, used by every query that can return a
passage — vector, keyword, exact clause, amendment, citation and file routes."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, false, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chunk import Chunk
from app.models.document import Document
from app.models.user import Role, User, UserPackage

UNRESTRICTED_ROLES = {Role.admin.value, Role.head_office.value}


@dataclass(frozen=True)
class AccessScope:
    user_id: uuid.UUID
    role: str
    package_ids: frozenset[uuid.UUID]

    def is_unrestricted(self) -> bool:
        return self.role in UNRESTRICTED_ROLES

    def describe(self) -> dict[str, Any]:
        return {"role": self.role, "packages": sorted(str(p) for p in self.package_ids)}


async def scope_for(session: AsyncSession, user: User) -> AccessScope:
    if user.role in UNRESTRICTED_ROLES:
        return AccessScope(user_id=user.id, role=user.role, package_ids=frozenset())
    rows = await session.scalars(
        select(UserPackage.package_id).where(UserPackage.user_id == user.id)
    )
    return AccessScope(
        user_id=user.id, role=user.role, package_ids=frozenset(rows.all())
    )


def chunk_predicate(scope: AccessScope) -> ColumnElement[bool]:
    """SQL predicate on ``chunks``. Never filter after retrieval."""
    if scope.is_unrestricted():
        return true()
    if not scope.package_ids:
        return Chunk.package_scope.is_(None)
    return or_(
        Chunk.package_scope.is_(None),
        Chunk.package_scope.in_(scope.package_ids),
    )


def document_predicate(scope: AccessScope) -> ColumnElement[bool]:
    if scope.is_unrestricted():
        return true()
    if not scope.package_ids:
        return Document.package_scope.is_(None)
    return or_(
        Document.package_scope.is_(None),
        Document.package_scope.in_(scope.package_ids),
    )


def never() -> ColumnElement[bool]:
    return false()

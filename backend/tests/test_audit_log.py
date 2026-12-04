from __future__ import annotations

import pytest
from sqlalchemy import delete, update
from sqlalchemy.exc import DBAPIError

from app.models.conversation import AuditLog


async def test_audit_log_is_append_only(session):
    session.add(
        AuditLog(actor_id=None, action="document.upload", entity="document", entity_id="abc")
    )
    await session.commit()

    with pytest.raises(DBAPIError):
        await session.execute(update(AuditLog).values(action="tampered"))
        await session.commit()
    await session.rollback()

    with pytest.raises(DBAPIError):
        await session.execute(delete(AuditLog))
        await session.commit()
    await session.rollback()

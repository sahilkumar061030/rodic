"""Postgres-backed job queue: SELECT ... FOR UPDATE SKIP LOCKED.

No broker, and the claim, the state change and the payload are in one
transaction, so a crashed worker cannot lose a job.
"""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import get_clock
from app.core.config import settings
from app.core.logging import get_logger
from app.models.conversation import Job

log = get_logger(__name__)

KIND_INDEX_VERSION = "index_version"


async def enqueue(
    session: AsyncSession, kind: str, payload: dict[str, Any]
) -> Job:
    job = Job(kind=kind, payload=payload, status="queued", run_after=get_clock().now())
    session.add(job)
    await session.flush()
    return job


async def claim(session: AsyncSession) -> Job | None:
    now = get_clock().now()
    stmt = (
        select(Job)
        .where(Job.status == "queued", Job.run_after <= now)
        .order_by(Job.run_after.asc())
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    job = await session.scalar(stmt)
    if job is None:
        return None
    job.status = "processing"
    job.attempts += 1
    job.locked_at = now
    await session.commit()
    return job


async def finish(session: AsyncSession, job: Job) -> None:
    job.status = "done"
    job.last_error = None
    await session.commit()


async def fail(session: AsyncSession, job: Job, error: str) -> bool:
    """Returns True if the job was requeued."""
    if job.attempts < settings.job_max_attempts:
        job.status = "queued"
        job.last_error = error[:1000]
        job.run_after = get_clock().now() + timedelta(seconds=2**job.attempts)
        await session.commit()
        log.warning("job_requeued", job_id=str(job.id), attempt=job.attempts, error=error)
        return True

    job.status = "failed"
    job.last_error = error[:1000]
    await session.commit()
    log.error("job_failed", job_id=str(job.id), attempts=job.attempts, error=error)
    return False


async def pending_count(session: AsyncSession) -> int:
    rows = await session.scalars(
        select(Job.id).where(Job.status.in_(["queued", "processing"]))
    )
    return len(rows.all())


async def process_one(session: AsyncSession) -> bool:
    """Claim and run one job. Returns False when the queue is empty."""
    from app.ingestion.indexer import index_version

    job = await claim(session)
    if job is None:
        return False

    try:
        if job.kind == KIND_INDEX_VERSION:
            version_id = uuid.UUID(str(job.payload["version_id"]))
            await index_version(session, version_id)
        else:
            raise ValueError(f"Unknown job kind {job.kind!r}")
    except Exception as exc:  # noqa: BLE001 - the queue must survive any failure
        await session.rollback()
        job = await session.get(Job, job.id, populate_existing=True)
        if job is not None:
            await fail(session, job, f"{type(exc).__name__}: {exc}")
        return True

    job = await session.get(Job, job.id, populate_existing=True)
    if job is not None:
        await finish(session, job)
    return True

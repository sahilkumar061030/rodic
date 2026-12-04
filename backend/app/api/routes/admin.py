from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_admin
from app.core.config import settings
from app.core.db import get_session
from app.domain.variants.registry import list_variants
from app.models.conversation import AuditLog, Message
from app.models.document import AUTHORITY, DOC_TYPES, Document
from app.models.user import User
from app.schemas.chat import FeedbackOut
from app.services import feedback_service

router = APIRouter()


@router.get("/variants")
async def variants(_: User = Depends(get_admin)) -> dict:
    return {"active": settings.variant.upper(), "variants": list_variants()}


@router.get("/meta")
async def meta(_: User = Depends(get_admin)) -> dict:
    return {
        "doc_types": list(DOC_TYPES),
        "authority": AUTHORITY,
        "not_found_message": settings.not_found_message,
        "min_cosine": settings.min_cosine,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "embedding_model": settings.embedding_model,
    }


@router.get("/feedback", response_model=list[FeedbackOut])
async def list_feedback(
    rating: str | None = Query(default=None, pattern="^(up|down)$"),
    since: date | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    _: User = Depends(get_admin),
    session: AsyncSession = Depends(get_session),
) -> list[FeedbackOut]:
    return await feedback_service.list_feedback(
        session, rating=rating, since=since, limit=limit
    )


@router.get("/metrics")
async def metrics(
    _: User = Depends(get_admin), session: AsyncSession = Depends(get_session)
) -> dict:
    answers = (
        await session.execute(
            select(
                func.count(Message.id),
                func.coalesce(func.avg(Message.latency_ms), 0),
                func.coalesce(func.sum(Message.cost_micro_usd), 0),
                func.coalesce(func.sum(Message.dropped_statements), 0),
                func.count(Message.id).filter(Message.not_found.is_(True)),
                func.count(Message.id).filter(Message.degraded.is_(True)),
            ).where(Message.role == "assistant")
        )
    ).one()

    counts = await feedback_service.summary(session)
    documents = (
        await session.execute(
            select(Document.status, func.count(Document.id)).group_by(Document.status)
        )
    ).all()

    total_answers = int(answers[0] or 0)
    return {
        "answers": total_answers,
        "avg_latency_ms": round(float(answers[1] or 0)),
        "total_cost_usd": round(int(answers[2] or 0) / 1_000_000, 6),
        "dropped_statements": int(answers[3] or 0),
        "not_found_rate": (
            round(int(answers[4] or 0) / total_answers, 3) if total_answers else 0.0
        ),
        "degraded_answers": int(answers[5] or 0),
        "feedback": counts,
        "documents_by_status": {status: int(count) for status, count in documents},
    }


@router.get("/audit")
async def audit(
    limit: int = Query(default=100, ge=1, le=500),
    _: User = Depends(get_admin),
    session: AsyncSession = Depends(get_session),
) -> list[dict]:
    rows = (
        await session.scalars(
            select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)
        )
    ).all()
    return [
        {
            "id": row.id,
            "actor_id": str(row.actor_id) if row.actor_id else None,
            "action": row.action,
            "entity": row.entity,
            "entity_id": row.entity_id,
            "at": row.at.isoformat() if row.at else None,
        }
        for row in rows
    ]

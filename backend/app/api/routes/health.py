from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.ingestion.embed import embed_query

__all__ = ["router"]

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name, "env": settings.env}


@router.get("/health/db")
async def health_db(
    response: Response, session: AsyncSession = Depends(get_session)
) -> dict[str, str]:
    """Proves the three things the app actually needs from Postgres."""
    result = {"db": "fail", "vectors": "fail", "fts": "fail"}

    try:
        await session.execute(text("SELECT 1"))
        result["db"] = "ok"
    except Exception as exc:  # noqa: BLE001
        response.status_code = 503
        return {**result, "error": str(exc)[:200]}

    try:
        # Proves the pgvector operator class is installed, not that a model ran.
        await session.execute(
            text("SELECT '[1,2,3]'::vector <=> '[1,2,3]'::vector AS distance")
        )
        embed_query("health check")
        result["vectors"] = "ok"
    except Exception as exc:  # noqa: BLE001
        response.status_code = 503
        return {**result, "error": f"vector: {exc}"[:300]}

    try:
        await session.execute(
            text(
                "SELECT to_tsvector('english', 'compaction of the dbm layer') "
                "@@ websearch_to_tsquery('english', 'dbm compaction') AS match"
            )
        )
        result["fts"] = "ok"
    except Exception as exc:  # noqa: BLE001
        response.status_code = 503
        return {**result, "error": f"fts: {exc}"[:300]}

    return result

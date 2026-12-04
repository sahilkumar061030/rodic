"""Re-enqueue every document version and drain the queue. Safe to re-run:
chunk ids are deterministic, so indexing twice produces the same rows."""

from __future__ import annotations

import asyncio

from app.core.db import SessionLocal, engine
from app.core.logging import configure_logging
from app.ingestion.queue import KIND_INDEX_VERSION, enqueue, process_one
from app.models.document import DocumentVersion
from sqlalchemy import select


async def run() -> None:
    configure_logging()
    async with SessionLocal() as session:
        versions = (await session.scalars(select(DocumentVersion))).all()
        for version in versions:
            version.status = "queued"
            version.failure_reason = None
            await enqueue(session, KIND_INDEX_VERSION, {"version_id": str(version.id)})
        await session.commit()

        processed = 0
        while await process_one(session):
            processed += 1
        print(f"Re-indexed {processed} version(s).")


async def _main() -> None:
    try:
        await run()
    finally:
        await engine.dispose()


def main() -> None:
    asyncio.run(_main())


if __name__ == "__main__":
    main()

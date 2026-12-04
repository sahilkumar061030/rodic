"""The ingestion worker's main loop. Runs in its own container."""

from __future__ import annotations

import asyncio
import contextlib

from app.core.config import settings
from app.core.db import SessionLocal, engine
from app.core.logging import configure_logging, get_logger
from app.ingestion.queue import process_one

log = get_logger(__name__)


async def run() -> None:
    configure_logging()
    log.info("worker_started", poll_seconds=settings.worker_poll_seconds)
    try:
        while True:
            worked = False
            async with SessionLocal() as session:
                try:
                    worked = await process_one(session)
                except Exception as exc:  # noqa: BLE001 - never kill the loop
                    log.error("worker_iteration_failed", error=str(exc))
                    await session.rollback()
            if not worked:
                await asyncio.sleep(settings.worker_poll_seconds)
    finally:
        await engine.dispose()


def main() -> None:
    with contextlib.suppress(KeyboardInterrupt):  # pragma: no cover
        asyncio.run(run())


if __name__ == "__main__":
    main()

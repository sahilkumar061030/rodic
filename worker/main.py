"""Worker entrypoint. The implementation lives in the backend package so the
worker and the API can never drift apart."""

from __future__ import annotations

from app.ingestion.worker_loop import main

if __name__ == "__main__":
    main()

"""In-process rate limiting.

Assumes a single API process (documented limitation). Behind multiple workers,
move the bucket to Postgres or Redis.
"""

from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
    headers_enabled=True,
    storage_uri="memory://",
    enabled=True,
)


def chat_limit() -> str:
    return settings.chat_rate_limit

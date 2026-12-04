from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator


class LLMError(RuntimeError):
    """Raised when a provider cannot answer (missing key, 429 after retries...)."""


class LLMProvider(ABC):
    """Everything the app knows about a model. Swapping providers is one env var."""

    name: str = "base"
    model: str = ""
    degraded: bool = False

    @abstractmethod
    def stream(self, system: str, user: str) -> AsyncIterator[str]:
        """Yield raw text deltas. The caller assembles JSON Lines."""

    async def complete(self, system: str, user: str) -> str:
        parts: list[str] = []
        async for delta in self.stream(system, user):
            parts.append(delta)
        return "".join(parts)

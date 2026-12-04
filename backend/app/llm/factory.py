from __future__ import annotations

from app.core.config import settings
from app.core.logging import get_logger
from app.llm.base import LLMProvider
from app.llm.gemini import GeminiProvider
from app.llm.mock import MockProvider
from app.llm.ollama import OllamaProvider

log = get_logger(__name__)


def get_provider() -> LLMProvider:
    wanted = settings.llm_provider.lower()
    if wanted == "gemini":
        if not settings.llm_api_key:
            log.warning("llm_key_missing", fallback="mock")
            provider = MockProvider()
            provider.degraded = True
            return provider
        return GeminiProvider()
    if wanted == "ollama":
        return OllamaProvider()
    return MockProvider()

"""Gemini free tier over the REST API. No vendor SDK, so the model is just a
string in .env."""

from __future__ import annotations

import asyncio
import json
import random
from collections.abc import AsyncIterator

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.llm.base import LLMError, LLMProvider

log = get_logger(__name__)

RETRYABLE = {429, 500, 502, 503, 504}


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = api_key or settings.llm_api_key
        self.model = model or settings.llm_model
        if not self.api_key:
            raise LLMError("LLM_API_KEY is not set")

    def _url(self) -> str:
        return (
            f"{settings.llm_base_url}/models/{self.model}"
            f":streamGenerateContent?alt=sse&key={self.api_key}"
        )

    def _payload(self, system: str, user: str) -> dict:
        return {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": settings.llm_temperature,
                "maxOutputTokens": settings.llm_max_tokens,
                "responseMimeType": "text/plain",
            },
        }

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                async with httpx.AsyncClient(timeout=90.0) as client, client.stream(
                    "POST", self._url(), json=self._payload(system, user)
                ) as response:
                    if response.status_code in RETRYABLE:
                        body = (await response.aread()).decode("utf-8", "ignore")
                        raise LLMError(f"HTTP {response.status_code}: {body[:300]}")
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        raw = line[5:].strip()
                        if not raw or raw == "[DONE]":
                            continue
                        try:
                            data = json.loads(raw)
                        except json.JSONDecodeError:
                            continue
                        for candidate in data.get("candidates", []):
                            for part in candidate.get("content", {}).get("parts", []):
                                text = part.get("text")
                                if text:
                                    yield text
                return
            except (httpx.HTTPError, LLMError) as exc:
                last_error = exc
                if attempt == 2:
                    break
                delay = (2**attempt) + random.uniform(0, 0.4)
                log.warning("llm_retry", attempt=attempt + 1, delay=round(delay, 2), error=str(exc))
                await asyncio.sleep(delay)
        raise LLMError(f"Gemini failed after 3 attempts: {last_error}")

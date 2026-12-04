"""Static price table, used only for the cost column. Not billing."""

from __future__ import annotations

# USD per 1M tokens: (input, output)
RATES: dict[str, tuple[float, float]] = {
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-1.5-flash": (0.075, 0.30),
    "mock-deterministic": (0.0, 0.0),
    "llama3.1": (0.0, 0.0),
}


def estimate_cost_micro_usd(model: str, tokens_in: int, tokens_out: int) -> int:
    price_in, price_out = RATES.get(model, (0.0, 0.0))
    usd = (tokens_in / 1_000_000) * price_in + (tokens_out / 1_000_000) * price_out
    return int(round(usd * 1_000_000))

"""Reciprocal Rank Fusion.

Rank-based on purpose: cosine similarity and ts_rank live on different scales,
so fusing by score would let one arm dominate. RRF only needs the order.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable

DEFAULT_K = 60


def rrf(rank_lists: Iterable[list[uuid.UUID]], k: int = DEFAULT_K) -> dict[uuid.UUID, float]:
    scores: dict[uuid.UUID, float] = {}
    for ranked in rank_lists:
        for position, chunk_id in enumerate(ranked):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + position + 1)
    return scores


def order(scores: dict[uuid.UUID, float], limit: int) -> list[uuid.UUID]:
    return [
        chunk_id
        for chunk_id, _ in sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:limit]
    ]

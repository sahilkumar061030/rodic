"""Local embeddings. No API cost, no network at query time.

`EMBEDDING_BACKEND=hash` produces deterministic pseudo-embeddings so CI and
`make test` never download a 130 MB model.
"""

from __future__ import annotations

import hashlib
import math
from functools import lru_cache

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)


def hash_vector(text: str, dim: int | None = None) -> list[float]:
    """Deterministic, L2-normalised vector derived from the text digest."""
    dim = dim or settings.embedding_dim
    values: list[float] = []
    counter = 0
    while len(values) < dim:
        digest = hashlib.sha256(f"{text}\x00{counter}".encode()).digest()
        for i in range(0, len(digest), 4):
            word = int.from_bytes(digest[i : i + 4], "big")
            values.append((word / 2**32) * 2.0 - 1.0)
            if len(values) >= dim:
                break
        counter += 1
    norm = math.sqrt(sum(v * v for v in values)) or 1.0
    return [v / norm for v in values]


@lru_cache(maxsize=1)
def _model():  # pragma: no cover - imports a heavy optional dependency
    from sentence_transformers import SentenceTransformer

    log.info("embedding_model_load", model=settings.embedding_model)
    return SentenceTransformer(
        settings.embedding_model, cache_folder=str(settings.models_dir), device="cpu"
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    if settings.embedding_backend == "hash":
        return [hash_vector(t) for t in texts]

    model = _model()
    vectors = model.encode(
        texts,
        batch_size=settings.embedding_batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )
    return [v.tolist() for v in vectors]


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]

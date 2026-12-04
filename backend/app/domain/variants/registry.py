from __future__ import annotations

from app.core.config import settings
from app.core.errors import NotSupported
from app.domain.variants.base import Variant
from app.domain.variants.variant_a import VARIANT as VARIANT_A
from app.domain.variants.variant_b_stub import VARIANT as VARIANT_B
from app.domain.variants.variant_c_stub import VARIANT as VARIANT_C
from app.domain.variants.variant_d_stub import VARIANT as VARIANT_D

_REGISTRY: dict[str, Variant] = {
    "A": VARIANT_A,
    "B": VARIANT_B,
    "C": VARIANT_C,
    "D": VARIANT_D,
}


def get_variant(code: str | None = None) -> Variant:
    key = (code or settings.variant).upper()
    variant = _REGISTRY.get(key)
    if variant is None:
        raise NotSupported(f"Unknown variant {key!r}; expected one of A, B, C, D")
    return variant


def list_variants() -> list[dict[str, object]]:
    active = settings.variant.upper()
    return [
        {
            "code": v.code,
            "name": v.name,
            "implemented": not v.pending,
            "active": v.code == active,
        }
        for v in _REGISTRY.values()
    ]

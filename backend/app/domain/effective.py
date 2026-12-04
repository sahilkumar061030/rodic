from __future__ import annotations

from datetime import date

from app.core.clock import Clock


def in_force(effective: date | None, as_on: date) -> bool:
    """A document or amendment is in force on ``as_on`` if it took effect by
    then. Inclusive: a change effective today applies today."""
    if effective is None:
        return True
    return effective <= as_on


def as_on_or_today(as_on: date | None, clock: Clock) -> date:
    return as_on if as_on is not None else clock.today()


def is_after(effective: date | None, as_on: date) -> bool:
    return effective is not None and effective > as_on

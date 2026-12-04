"""Every 'now' in the system comes from here, so amendments and 'as on' dates
are testable at a fixed instant."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime: ...

    def today(self) -> date: ...


class SystemClock:
    """Production clock: UTC-aware instants, UTC calendar dates."""

    def now(self) -> datetime:
        return datetime.now(tz=UTC)

    def today(self) -> date:
        return self.now().date()


class FixedClock:
    """Test clock pinned to one instant."""

    def __init__(self, instant: datetime | date) -> None:
        if isinstance(instant, date) and not isinstance(instant, datetime):
            instant = datetime(instant.year, instant.month, instant.day, 12, 0, tzinfo=UTC)
        self._instant = instant if instant.tzinfo else instant.replace(tzinfo=UTC)

    def now(self) -> datetime:
        return self._instant

    def today(self) -> date:
        return self._instant.date()


_clock: Clock = SystemClock()


def set_clock(clock: Clock) -> None:
    """Swap the process clock. Used by tests and by the worker's replay mode."""
    global _clock
    _clock = clock


def get_clock() -> Clock:
    return _clock

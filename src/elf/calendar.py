"""Unlock times for AoC days. A day unlocks at midnight in America/New_York."""

from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

AOC_TZ = ZoneInfo("America/New_York")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def unlock_time(year: int, day: int) -> datetime:
    return datetime(year, 12, day, tzinfo=AOC_TZ)


def is_unlocked(year: int, day: int, now: datetime) -> bool:
    return now >= unlock_time(year, day)


def latest_open_day(year: int, days: int, now: datetime) -> int | None:
    """Give the highest day that is unlocked, or None if no day is unlocked."""
    open_days = [d for d in range(1, days + 1) if is_unlocked(year, d, now)]
    return open_days[-1] if open_days else None

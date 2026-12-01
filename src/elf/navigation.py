"""Where `elf`, `elf next` and `elf day N` open the page."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from .calendar import latest_open_day


def today_path(year: int, days: int, now: datetime) -> str:
    day = latest_open_day(year, days, now)
    return f"day/{day}" if day else ""


def next_path(year: int, days: int, now: datetime, solved_parts: Callable[[int], set[int]]) -> str:
    """The first part that is not solved on the latest open day.

    `solved_parts` must read the local cache only, so this sends no request.
    """
    day = latest_open_day(year, days, now)
    if day is None:
        return ""
    solved = solved_parts(day)
    for part in (1, 2):
        if part not in solved:
            return f"day/{day}/{part}"
    return f"day/{day}"

"""Where `elf`, `elf next` and `elf day N` open the page."""

from __future__ import annotations

from collections.abc import Callable


def today_path(known_days: int) -> str:
    return f"day/{known_days}" if known_days else ""


def next_path(known_days: int, solved_parts: Callable[[int], set[int]]) -> str:
    """The first part that is not solved on the latest posted day.

    `solved_parts` must read the local cache only, so this sends no request.
    """
    if not known_days:
        return ""
    solved = solved_parts(known_days)
    for part in (1, 2):
        if part not in solved:
            return f"day/{known_days}/{part}"
    return f"day/{known_days}"

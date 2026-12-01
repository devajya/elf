"""EventDays: find how many days the event has, with one request for each day.

AoC does not say how many days an event has (2025 had 12). After a day unlocks,
elf checks one time if that day is posted:

- Posted: the day opens, and elf waits for the next day.
- Not posted one hour after the unlock: the event is complete. elf stops checking forever.
- No answer (network error), or "not posted" in the first hour (for example, a clock
  that is a few seconds early): elf tries again later.

The state is in a small JSON file, so each day is checked one time only, also after a restart.
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Protocol

from .calendar import is_unlocked, unlock_time

MAX_DAYS = 25  # AoC never had more than 25 days
GRACE = timedelta(hours=1)  # "not posted" counts as final only after this time
RETRY_SECONDS = 60.0  # minimum time between two checks of the same day


class DayProbe(Protocol):
    def is_posted(self, year: int, day: int) -> bool | None:
        """True: posted. False: not posted. None: unknown (for example, a network error)."""
        ...


@dataclass
class EventState:
    known: int = 0  # days 1..known are posted
    stopped: bool = False  # the event has no more days
    retry_day: int = 0
    retry_after: float = 0.0  # wall time (epoch seconds)


class EventDays:
    def __init__(
        self,
        year: int,
        probe: DayProbe,
        state_path: Path,
        clock: Callable[[], datetime],
        wall: Callable[[], float] = time.time,
    ) -> None:
        self.year = year
        self.probe = probe
        self.path = state_path
        self.clock = clock
        self.wall = wall
        self._lock = threading.Lock()

    def _load(self) -> EventState:
        try:
            return EventState(**json.loads(self.path.read_text(encoding="utf-8")))
        except (FileNotFoundError, ValueError, TypeError):
            return EventState()

    def _save(self, state: EventState) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(asdict(state)), encoding="utf-8")

    def state(self) -> EventState:
        """Check the days that unlocked since the last check, then give the state."""
        with self._lock:
            state = self._load()
            before = asdict(state)
            while not state.stopped and state.known < MAX_DAYS:
                day = state.known + 1
                now = self.clock()
                if not is_unlocked(self.year, day, now):
                    break
                if state.retry_day == day and self.wall() < state.retry_after:
                    break
                posted = self.probe.is_posted(self.year, day)
                if posted:
                    state.known = day
                elif posted is False and now >= unlock_time(self.year, day) + GRACE:
                    state.stopped = True
                else:
                    state.retry_day, state.retry_after = day, self.wall() + RETRY_SECONDS
                    break
            if asdict(state) != before:
                self._save(state)
            return state

    def known(self) -> int:
        return self.state().known

    def next_day(self) -> int | None:
        """The day after the known days, if the event can still have it."""
        state = self.state()
        return None if state.stopped or state.known >= MAX_DAYS else state.known + 1

    def is_open(self, day: int) -> bool:
        return 1 <= day <= self.known()

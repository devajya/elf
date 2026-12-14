"""EventDays: find how many days the event has, with few requests.

AoC does not say how many days an event has (2025 had 12). AoC posts the days in
sequence, so when a day is posted, all the days before it are posted too. elf checks
the latest unlocked day first:

- Posted: all the unlocked days open. This is one request, also after many days away.
- Not posted one hour after the unlock: the event is complete. A binary search finds
  the last posted day. Then elf does not check again.
- No answer (network error), or "not posted" in the first hour (for example, a clock
  that is a few seconds early): elf tries again later.

The state is in a small JSON file. elf saves it also after an error or Ctrl+C, so a
restart does not check a known day again.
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

from .calendar import latest_open_day, unlock_time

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
            try:
                self._check(state)
            finally:
                if asdict(state) != before:
                    self._save(state)
            return state

    def _check(self, state: EventState) -> None:
        if state.stopped or self.wall() < state.retry_after:
            return
        now = self.clock()
        # Days known+1 to top can be posted. Check top first, then do a binary search.
        top = latest_open_day(self.year, MAX_DAYS, now) or 0
        ended = False
        day = top
        while state.known < top:
            posted = self.probe.is_posted(self.year, day)
            if posted:
                state.known = day
            elif posted is False and now >= unlock_time(self.year, day) + GRACE:
                top, ended = day - 1, True
            else:
                state.retry_day, state.retry_after = day, self.wall() + RETRY_SECONDS
                if posted is None:
                    return
                # "Not posted" in the first hour: check this day later, but the days before it now.
                top = day - 1
            day = (state.known + top + 1) // 2
        if ended:
            state.stopped = True

    def known(self) -> int:
        return self.state().known

    def next_day(self) -> int | None:
        """The day after the known days, if the event can still have it."""
        state = self.state()
        return None if state.stopped or state.known >= MAX_DAYS else state.known + 1

    def is_open(self, day: int) -> bool:
        return 1 <= day <= self.known()

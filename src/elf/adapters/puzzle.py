"""PuzzleSource: puzzle text, inputs and submits.

`PolicySource` wraps any source and applies the AoC request rules (see slices.md).
`AocdSource` (in aocd_source.py) is the real source. `FakeSource` (fake.py) is for
tests and demo mode.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Protocol

from bs4 import BeautifulSoup

from ..calendar import is_unlocked

REFRESH_INTERVAL = 60.0  # seconds between two "Check AoC" requests for one day


@dataclass
class PuzzlePage:
    title: str
    articles: list[str]  # inner HTML of each puzzle part
    solved: list[int]
    answers: dict[int, str] = field(default_factory=dict)


SubmitStatus = Literal["correct", "wrong", "blocked", "already_solved"]


@dataclass
class SubmitResult:
    status: SubmitStatus
    message: str


@dataclass
class TestCase:
    __test__ = False  # not a pytest class

    part: int
    input: str
    expected: str


class SourceError(Exception):
    status = 502

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class BadRequest(SourceError):
    status = 400


class NotLoggedIn(SourceError):
    status = 401


class Locked(SourceError):
    status = 423


class Busy(SourceError):
    status = 409


class TooSoon(SourceError):
    status = 429


class PuzzleSource(Protocol):
    def solved_parts(self, day: int) -> set[int]:
        """Solved parts from the local cache only. Never sends a request."""
        ...

    def page(self, day: int) -> PuzzlePage: ...

    def input(self, day: int) -> str: ...

    def refresh(self, day: int) -> PuzzlePage:
        """Get the puzzle page from the server one time, to find new solved parts."""
        ...

    def submit(self, day: int, part: int, answer: str) -> SubmitResult: ...

    def examples(self, day: int) -> list[TestCase]: ...


def parse_puzzle_html(html: str) -> tuple[str, list[str]]:
    """Give the title and the inner HTML of each puzzle article."""
    soup = BeautifulSoup(html, "html.parser")
    articles = soup.find_all("article", class_="day-desc")
    title = ""
    if articles and (h2 := articles[0].find("h2")):
        title = h2.get_text().strip("- ").split(": ", 1)[-1]
    return title, [a.decode_contents() for a in articles]


class PolicySource:
    """Apply the request rules in front of a real source."""

    def __init__(
        self,
        inner: PuzzleSource,
        year: int,
        days: int,
        clock: Callable[[], datetime],
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self.inner = inner
        self.year = year
        self.days = days
        self.clock = clock
        self.monotonic = monotonic
        self._last_refresh: dict[int, float] = {}
        self._submit_lock = threading.Lock()

    def _check_open(self, day: int) -> None:
        if not 1 <= day <= self.days:
            raise Locked(f"day {day} is not in this event")
        if not is_unlocked(self.year, day, self.clock()):
            raise Locked(f"day {day} is not unlocked yet")

    def solved_parts(self, day: int) -> set[int]:
        if not 1 <= day <= self.days or not is_unlocked(self.year, day, self.clock()):
            return set()
        return self.inner.solved_parts(day)

    def page(self, day: int) -> PuzzlePage:
        self._check_open(day)
        return self.inner.page(day)

    def input(self, day: int) -> str:
        self._check_open(day)
        return self.inner.input(day)

    def refresh(self, day: int) -> PuzzlePage:
        self._check_open(day)
        now = self.monotonic()
        last = self._last_refresh.get(day)
        if last is not None and now - last < REFRESH_INTERVAL:
            wait = REFRESH_INTERVAL - (now - last)
            raise TooSoon(f"wait {wait:.0f} s before you check AoC again", retry_after=wait)
        self._last_refresh[day] = now
        return self.inner.refresh(day)

    def submit(self, day: int, part: int, answer: str) -> SubmitResult:
        self._check_open(day)
        answer = answer.strip()
        if part not in (1, 2):
            raise BadRequest("part must be 1 or 2")
        if not answer or answer == "None":
            raise BadRequest("the answer is empty")
        if part == 2 and 1 not in self.inner.solved_parts(day):
            raise BadRequest("solve part 1 first")
        if not self._submit_lock.acquire(blocking=False):
            raise Busy("a submit is already in progress")
        try:
            return self.inner.submit(day, part, answer)
        finally:
            self._submit_lock.release()

    def examples(self, day: int) -> list[TestCase]:
        self._check_open(day)
        return self.inner.examples(day)

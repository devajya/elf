"""The real PuzzleSource. It uses aocd for all traffic to adventofcode.com.

aocd caches inputs, puzzle pages, correct answers and submit results under
~/.config/aocd. This class reads that cache first. Some aocd properties (for example
`answered_a`) send a request each time a part is not solved, so this class reads the
cache files directly and calls the network only at the points below:

- `page`: when there is no cached page, or when the cache is older than the solved state.
- `input`: one time, when there is no cached input.
- `refresh`: always one request (PolicySource limits how often).
- `submit`: one POST, unless aocd blocks a certainly wrong answer.
"""

from __future__ import annotations

import functools
import logging
import os
import threading

from importlib.metadata import version

import aocd.models
import aocd.utils
import urllib3
from aocd.exceptions import AocdError, DeadTokenError, PuzzleLockedError
from aocd.examples import Page
from aocd.models import Puzzle, _load_example_parser, default_user

from .. import REPO_URL, __version__
from .puzzle import Locked, NotLoggedIn, PuzzlePage, SourceError, SubmitResult, TestCase, parse_puzzle_html

log = logging.getLogger(__name__)

LOGIN_HINT = "run `elf login` in a terminal"


def set_user_agent() -> None:
    """AoC asks automated tools to identify themselves in the User-Agent header."""
    ua = f"{REPO_URL} v{__version__} (via advent-of-code-data v{version('advent-of-code-data')})"
    aocd.utils.http.pool_manager.headers["User-Agent"] = ua


class AocdProbe:
    """DayProbe for adventofcode.com. One GET of the public puzzle page, without the cookie."""

    def is_posted(self, year: int, day: int) -> bool | None:
        set_user_agent()
        url = f"https://adventofcode.com/{year}/day/{day}"
        try:
            resp = aocd.utils.http.get(url, token=None, redirect=False)
        except urllib3.exceptions.HTTPError as err:
            log.warning("cannot check %s: %s", url, err)
            return None
        if resp.status == 404:
            return False
        if resp.status != 200:
            return None
        # Save the page in the aocd cache (the part 1 page is the same for all users),
        # so that the first view of the day does not need another request.
        prose0 = aocd.models.AOCD_DATA_DIR / "prose" / f"{year}_{day:02d}_prose.0.html"
        text = resp.data.decode(errors="replace")
        if not prose0.exists() and "Advent of Code" in text:
            prose0.parent.mkdir(parents=True, exist_ok=True)
            prose0.write_text(text, encoding="utf-8")
        return True


def _translate_errors(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SourceError:
            raise
        except DeadTokenError as err:
            raise NotLoggedIn(f"the AoC session is not valid: {LOGIN_HINT}") from err
        except PuzzleLockedError as err:
            raise Locked(str(err)) from err
        except AocdError as err:
            if "Missing session ID" in str(err):
                raise NotLoggedIn(f"no AoC session: {LOGIN_HINT}") from err
            raise SourceError(str(err)) from err
        except urllib3.exceptions.HTTPError as err:
            raise SourceError(f"cannot connect to adventofcode.com: {err}") from err

    return wrapper


class AocdSource:
    def __init__(self, year: int) -> None:
        set_user_agent()
        self.year = year
        self._puzzles: dict[int, Puzzle] = {}
        self._tried: set[tuple[int, int]] = set()  # (day, state) page requests done
        self._lock = threading.Lock()

    def _puzzle(self, day: int) -> Puzzle:
        # aocd's default_user() prints a long error each time there is no token. Check first.
        if not os.environ.get("AOC_SESSION") and not (aocd.models.AOCD_CONFIG_DIR / "token").is_file():
            raise NotLoggedIn(f"no AoC session: {LOGIN_HINT}")
        with self._lock:
            if day not in self._puzzles:
                self._puzzles[day] = Puzzle(self.year, day, user=default_user())
            return self._puzzles[day]

    @staticmethod
    def _cached_state(p: Puzzle) -> int:
        """-1: no cached page, 0: part 1 page, 1: part 2 page, 2: both parts solved page."""
        for state, path in ((2, p.prose2_path), (1, p.prose1_path), (0, p.prose0_path)):
            if path.is_file():
                return state
        return -1

    @staticmethod
    def _solved(p: Puzzle) -> set[int]:
        return {n for n, path in ((1, p.answer_a_path), (2, p.answer_b_path)) if path.is_file()}

    def solved_parts(self, day: int) -> set[int]:
        try:
            return self._solved(self._puzzle(day))
        except (SourceError, AocdError, urllib3.exceptions.HTTPError):
            return set()

    @_translate_errors
    def page(self, day: int) -> PuzzlePage:
        p = self._puzzle(day)
        solved = self._solved(p)
        want = len(solved)
        # Rule 3: one request for each state. Try each state one time per process only.
        if self._cached_state(p) < want and (day, want) not in self._tried:
            self._tried.add((day, want))
            p._request_puzzle_page()
        html = p._get_prose()  # sends a request only if no page is cached
        title, articles = parse_puzzle_html(html)
        solved = self._solved(p)
        answers = {n: (p.answer_a_path if n == 1 else p.answer_b_path).read_text().strip() for n in solved}
        return PuzzlePage(title=title, articles=articles, solved=sorted(solved), answers=answers)

    @_translate_errors
    def input(self, day: int) -> str:
        return self._puzzle(day).input_data

    @_translate_errors
    def refresh(self, day: int) -> PuzzlePage:
        p = self._puzzle(day)
        p._request_puzzle_page()
        return self.page(day)

    @_translate_errors
    def submit(self, day: int, part: int, answer: str) -> SubmitResult:
        p = self._puzzle(day)
        before = self._solved(p)
        if part in before:
            return SubmitResult("already_solved", f"part {part} is already solved")
        n_results = len(p.submit_results)
        # reopen=False: do not open a browser tab. precheck=False: do not get the
        # puzzle page before each POST (we know the solved state from the cache, and
        # the server answers "Did you already complete it" if the cache is old).
        # If the server says "wait", aocd waits for that time and sends again.
        p._submit(value=answer, part=part, reopen=False, quiet=True, precheck=False)
        if part in self._solved(p):
            return SubmitResult("correct", "That's the right answer!")
        results = p.submit_results
        if len(results) == n_results:
            return SubmitResult("blocked", "aocd did not send this answer: an earlier result shows that it is wrong")
        message = " ".join(results[-1]["message"].split())
        if "not the right answer" in message:
            return SubmitResult("wrong", message)
        if "Did you already complete it" in message:
            return SubmitResult("already_solved", message)
        raise SourceError(message)

    @_translate_errors
    def examples(self, day: int) -> list[TestCase]:
        # Parse the cached page. Do not use Puzzle.examples: it can send a request each time.
        html = self._puzzle(day)._get_prose()
        try:
            found = _load_example_parser()(Page.from_raw(html), [])
        except Exception as err:  # the parser is a plugin and can fail in many ways
            log.warning("example parser failed: %r", err)
            return []
        cases = []
        for ex in found:
            for part, answer in ((1, ex.answer_a), (2, ex.answer_b)):
                if answer:
                    cases.append(TestCase(part=part, input=ex.input_data, expected=str(answer)))
        return cases

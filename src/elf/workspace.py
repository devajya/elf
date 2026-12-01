"""The solutions workspace on disk: <workspace>/dayNN/solution.py. One workspace is one year."""

from __future__ import annotations

import os
import tempfile
import tomllib
from pathlib import Path

import tomli_w

from .adapters.puzzle import TestCase

TESTS_HEADER = "# Test cases for this day. elf compares the answer with `expected` as text.\n\n"

TEMPLATE = '''"""Advent of Code {year}, day {day}."""


def part1(data: str):
    ...


def part2(data: str):
    ...
'''

GITIGNORE = """# AoC asks people not to share inputs or puzzle text.
input.txt
tests.toml
__pycache__/
# elf state (for example, which days are posted)
.elf/
"""


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


class Workspace:
    def __init__(self, root: Path, year: int) -> None:
        self.root = root
        self.year = year

    def prepare(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        gitignore = self.root / ".gitignore"
        if not gitignore.exists():
            gitignore.write_text(GITIGNORE, encoding="utf-8")

    def day_dir(self, day: int) -> Path:
        return self.root / f"day{day:02d}"

    def solution_path(self, day: int) -> Path:
        return self.day_dir(day) / "solution.py"

    @property
    def state_dir(self) -> Path:
        return self.root / ".elf"

    def tests_path(self, day: int) -> Path:
        return self.day_dir(day) / "tests.toml"

    def read_solution(self, day: int) -> str:
        path = self.solution_path(day)
        if not path.exists():
            atomic_write(path, TEMPLATE.format(year=self.year, day=day))
        return path.read_text(encoding="utf-8")

    def write_solution(self, day: int, code: str) -> None:
        atomic_write(self.solution_path(day), code)

    def read_tests(self, day: int) -> list[TestCase]:
        path = self.tests_path(day)
        if not path.exists():
            return []
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
        return [TestCase(int(t["part"]), str(t["input"]), str(t["expected"])) for t in raw.get("test", [])]

    def write_tests(self, day: int, tests: list[TestCase]) -> None:
        doc = {"test": [{"part": t.part, "expected": t.expected, "input": t.input} for t in tests]}
        atomic_write(self.tests_path(day), TESTS_HEADER + tomli_w.dumps(doc, multiline_strings=True))

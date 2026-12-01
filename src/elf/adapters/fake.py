"""An offline PuzzleSource for tests and demo mode (`ELF_DEMO=1`).

The demo puzzle is original text. It is not AoC text.
Part 1: the sum of the numbers. Part 2: the sum of the squares.
"""

from __future__ import annotations

import random

from .puzzle import PuzzlePage, SubmitResult, TestCase

EXAMPLE = "3\n1\n4\n1\n5"

PART1 = f"""<h2>--- Day {{day}}: Sleigh Ballast ---</h2>
<p>The elves load the sleigh with sacks of coal. Each line of your input is the weight of one sack.</p>
<p>For example:</p>
<pre><code>{EXAMPLE}</code></pre>
<p>The total weight is <code><em>14</em></code>.</p>
<p><em>What is the total weight of all the sacks?</em></p>"""

PART2 = """<h2 id="part2">--- Part Two ---</h2>
<p>The reindeer feel the square of each weight. In the example, that is <code><em>52</em></code>.</p>
<p><em>What is the sum of the squares of all the weights?</em></p>"""


def demo_input(day: int) -> str:
    rng = random.Random(day)
    return "\n".join(str(rng.randint(1, 999)) for _ in range(200))


def demo_answers(day: int) -> dict[int, str]:
    nums = [int(x) for x in demo_input(day).splitlines()]
    return {1: str(sum(nums)), 2: str(sum(n * n for n in nums))}


class FakeSource:
    def __init__(self) -> None:
        self.solved: dict[int, set[int]] = {}
        self.requests: list[str] = []  # each call that a real source sends to the server
        self.site_solved: dict[int, set[int]] = {}  # parts solved on the web site only

    def solved_parts(self, day: int) -> set[int]:
        return set(self.solved.get(day, set()))

    def page(self, day: int) -> PuzzlePage:
        solved = self.solved_parts(day)
        articles = [PART1.format(day=day)] + ([PART2] if 1 in solved else [])
        answers = {n: demo_answers(day)[n] for n in solved}
        return PuzzlePage(title="Sleigh Ballast", articles=articles, solved=sorted(solved), answers=answers)

    def input(self, day: int) -> str:
        return demo_input(day)

    def refresh(self, day: int) -> PuzzlePage:
        self.requests.append(f"page {day}")
        self.solved.setdefault(day, set()).update(self.site_solved.get(day, set()))
        return self.page(day)

    def submit(self, day: int, part: int, answer: str) -> SubmitResult:
        if part in self.solved_parts(day):
            return SubmitResult("already_solved", f"part {part} is already solved")
        self.requests.append(f"submit {day} {part}")
        expected = demo_answers(day)[part]
        if answer == expected:
            self.solved.setdefault(day, set()).add(part)
            return SubmitResult("correct", "That's the right answer!")
        hint = "too high" if answer.isdigit() and int(answer) > int(expected) else "too low"
        return SubmitResult("wrong", f"That's not the right answer; your answer is {hint}.")

    def examples(self, day: int) -> list[TestCase]:
        return [TestCase(1, EXAMPLE, "14"), TestCase(2, EXAMPLE, "52")]


class FakeProbe:
    """DayProbe for tests and demo mode: days 1..last_day are posted."""

    def __init__(self, last_day: int = 12) -> None:
        self.last_day = last_day
        self.calls: list[int] = []

    def is_posted(self, year: int, day: int) -> bool | None:
        self.calls.append(day)
        return day <= self.last_day

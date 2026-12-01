"""AocdSource against a fake HTTP client. Each test counts the requests to AoC."""

from __future__ import annotations

from dataclasses import dataclass

import aocd.models
import pytest

from elf.adapters.aocd_source import AocdSource
from elf.adapters.puzzle import NotLoggedIn

TOKEN = "testtoken1234"
ANSWER_1 = "14"


@dataclass
class Resp:
    status: int
    data: bytes


def page_html(solved: int) -> str:
    part1 = '<article class="day-desc"><h2>--- Day 1: Test Day ---</h2><p>Part one.</p></article>'
    part2 = '<article class="day-desc"><h2 id="part2">--- Part Two ---</h2><p>Part two.</p></article>'
    body = part1
    if solved >= 1:
        body += f"<p>Your puzzle answer was <code>{ANSWER_1}</code>.</p>"
        body += part2
        body += "<p>The first half of this puzzle is complete! It provides one gold star: *</p>"
    return f"<html><head><title>Day 1 - Advent of Code 2026</title></head><body><main>{body}</main></body></html>"


class FakeAoc:
    def __init__(self) -> None:
        self.solved = 0
        self.gets: list[str] = []
        self.posts: list[dict] = []

    def get(self, url, token=None, redirect=True):
        self.gets.append(url)
        if url.endswith("/input"):
            return Resp(200, b"1\n2\n3\n")
        return Resp(200, page_html(self.solved).encode())

    def post(self, url, token, fields):
        self.posts.append(dict(fields))
        if fields["answer"] == ANSWER_1:
            self.solved = 1
            msg = "That's the right answer! You are one gold star closer."
        else:
            msg = "That's not the right answer; your answer is too low. Please wait one minute."
        return Resp(200, f"<html><body><main><article><p>{msg}</p></article></main></body></html>".encode())


@pytest.fixture
def aoc(tmp_path, monkeypatch) -> FakeAoc:
    fake = FakeAoc()
    monkeypatch.setattr(aocd.models, "http", fake)
    monkeypatch.setattr(aocd.models, "AOCD_DATA_DIR", tmp_path)
    monkeypatch.setattr(aocd.models, "AOCD_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(aocd.models.User, "_token2id", {TOKEN: "github.elf.1"})
    monkeypatch.setenv("AOC_SESSION", TOKEN)
    return fake


def test_page_is_requested_one_time(aoc):
    src = AocdSource(2026)
    page = src.page(1)
    assert page.title == "Test Day" and len(page.articles) == 1 and page.solved == []
    src.page(1)
    AocdSource(2026).page(1)  # a new process uses the disk cache
    assert len(aoc.gets) == 1


def test_input_is_requested_one_time(aoc):
    src = AocdSource(2026)
    assert src.input(1) == "1\n2\n3"
    assert AocdSource(2026).input(1) == "1\n2\n3"
    assert aoc.gets == ["https://adventofcode.com/2026/day/1/input"]


def test_correct_submit_then_part_two_page(aoc):
    src = AocdSource(2026)
    src.page(1)
    result = src.submit(1, 1, ANSWER_1)
    assert result.status == "correct"
    assert aoc.posts == [{"level": "1", "answer": ANSWER_1}]
    assert src.solved_parts(1) == {1}
    page = src.page(1)  # the cached page is older than the solved state: one request
    assert len(page.articles) == 2 and page.answers == {1: ANSWER_1}
    src.page(1)
    assert len(aoc.gets) == 2
    assert src.submit(1, 1, ANSWER_1).status == "already_solved"
    assert len(aoc.posts) == 1


def test_wrong_answer_is_not_sent_two_times(aoc):
    src = AocdSource(2026)
    first = src.submit(1, 1, "3")
    assert first.status == "wrong" and "too low" in first.message
    assert src.submit(1, 1, "3").status == "blocked"
    assert src.submit(1, 1, "2").status == "blocked"  # lower than a "too low" answer
    assert len(aoc.posts) == 1


def test_refresh_finds_a_part_solved_on_the_site(aoc):
    src = AocdSource(2026)
    src.page(1)
    aoc.solved = 1
    page = src.refresh(1)
    assert page.solved == [1] and len(page.articles) == 2


def test_no_token_means_not_logged_in(aoc, monkeypatch):
    monkeypatch.delenv("AOC_SESSION")
    src = AocdSource(2026)
    with pytest.raises(NotLoggedIn, match="elf login"):
        src.page(1)
    assert src.solved_parts(1) == set()
    assert aoc.gets == []


def test_user_agent_names_elf():
    import aocd.utils

    from elf.adapters.aocd_source import set_user_agent

    set_user_agent()
    ua = aocd.utils.http.pool_manager.headers["User-Agent"]
    assert ua.startswith("github.com/devajya/elf v") and "advent-of-code-data" in ua
    assert "@" not in ua  # no email address


def test_probe_reads_the_status_and_caches_the_page(tmp_path, monkeypatch):
    import aocd.utils

    from elf.adapters.aocd_source import AocdProbe

    calls = []

    class Http:
        pool_manager = aocd.utils.http.pool_manager

        def get(self, url, token=None, redirect=True):
            calls.append((url, token))
            return Resp(200, page_html(0).encode()) if url.endswith("/1") else Resp(404, b"not yet")

    monkeypatch.setattr(aocd.utils, "http", Http())
    monkeypatch.setattr(aocd.models, "AOCD_DATA_DIR", tmp_path)
    probe = AocdProbe()
    assert probe.is_posted(2026, 1) is True
    assert probe.is_posted(2026, 2) is False
    assert calls == [("https://adventofcode.com/2026/day/1", None), ("https://adventofcode.com/2026/day/2", None)]
    # The page is in the aocd cache, so the first page view sends no request.
    assert "Test Day" in (tmp_path / "prose" / "2026_01_prose.0.html").read_text()

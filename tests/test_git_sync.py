import subprocess

import pytest

from elf.adapters.sync import GitSync
from elf.workspace import Workspace


def git(cwd, *args) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


@pytest.fixture
def ws(tmp_path) -> Workspace:
    w = Workspace(tmp_path / "ws", 2026)
    w.prepare()
    w.write_solution(1, "def part1(data):\n    return 1\n")
    (w.day_dir(1) / "input.txt").write_text("secret input")
    w.tests_path(1).write_text("# puzzle text")
    return w


def test_commit_without_remote(ws):
    sync = GitSync(ws.root)
    result = sync.sync([ws.day_dir(1)], "solve 2026 day 01 part 1")
    assert result.committed and not result.pushed and "no remote" in result.message
    files = git(ws.root, "show", "--name-only", "--format=%s", "HEAD").split()
    assert files[:5] == ["solve", "2026", "day", "01", "part"]
    assert "2026/day01/solution.py" in files
    assert not any(f.endswith(("input.txt", "tests.toml")) for f in files)


def test_commit_and_push_to_a_remote(ws, tmp_path):
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    sync = GitSync(ws.root)
    sync.prepare()
    git(ws.root, "remote", "add", "origin", str(remote))
    result = sync.sync([ws.day_dir(1)], "solve 2026 day 01 part 1")
    assert result.pushed and result.message == "committed and pushed to origin"
    assert git(remote, "log", "--format=%s", "main").strip() == "solve 2026 day 01 part 1"


def test_no_changes_means_no_commit(ws):
    sync = GitSync(ws.root)
    assert sync.sync([ws.day_dir(1)], "first").committed
    again = sync.sync([ws.day_dir(1)], "second")
    assert not again.committed and again.message == "no changes to commit"


def test_other_staged_files_are_not_committed(ws):
    sync = GitSync(ws.root)
    sync.prepare()
    (ws.root / "notes.md").write_text("notes")
    git(ws.root, "add", "notes.md")
    sync.sync([ws.day_dir(1)], "solve")
    assert "notes.md" not in git(ws.root, "show", "--name-only", "--format=", "HEAD")


def test_push_failure_is_reported(ws, tmp_path):
    sync = GitSync(ws.root)
    sync.prepare()
    git(ws.root, "remote", "add", "origin", str(tmp_path / "missing.git"))
    result = sync.sync([ws.day_dir(1)], "solve")
    assert result.committed and not result.pushed and "push failed" in result.message

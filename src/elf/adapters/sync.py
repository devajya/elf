"""SolutionSync: save solved solutions to version control. GitSync commits and pushes."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol


@dataclass
class SyncResult:
    committed: bool
    pushed: bool
    message: str

    def to_json(self) -> dict:
        return asdict(self)


class SolutionSync(Protocol):
    def prepare(self) -> None: ...

    def sync(self, paths: list[Path], message: str) -> SyncResult: ...


class GitSync:
    """Commit only the given paths. Push if the repo has a remote.

    The workspace .gitignore keeps inputs and tests.toml out of git.
    """

    def __init__(self, root: Path, timeout: float = 60.0) -> None:
        self.root = root
        self.timeout = timeout

    def _git(self, *args: str) -> subprocess.CompletedProcess:
        # GIT_TERMINAL_PROMPT=0: fail at once if push needs a password, do not wait for input.
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        return subprocess.run(
            ["git", *args], cwd=self.root, env=env, capture_output=True, text=True, timeout=self.timeout, check=False
        )

    def prepare(self) -> None:
        if shutil.which("git") and not (self.root / ".git").exists():
            self.root.mkdir(parents=True, exist_ok=True)
            self._git("init", "-q", "-b", "main")

    def sync(self, paths: list[Path], message: str) -> SyncResult:
        if not shutil.which("git"):
            return SyncResult(False, False, "git is not installed")
        self.prepare()
        rel = [str(p.relative_to(self.root)) for p in paths]
        try:
            add = self._git("add", "--", *rel)
            if add.returncode != 0:
                return SyncResult(False, False, f"git add failed: {add.stderr.strip()}")
            if self._git("diff", "--cached", "--quiet", "--", *rel).returncode == 0:
                return SyncResult(False, False, "no changes to commit")
            commit = self._git("commit", "-q", "-m", message, "--", *rel)
            if commit.returncode != 0:
                return SyncResult(False, False, f"git commit failed: {(commit.stderr or commit.stdout).strip()}")
            remotes = self._git("remote").stdout.split()
            if not remotes:
                return SyncResult(True, False, "committed; the workspace has no remote, so nothing was pushed")
            remote = "origin" if "origin" in remotes else remotes[0]
            push = self._git("push", "-q", "-u", remote, "HEAD")
            if push.returncode != 0:
                return SyncResult(True, False, f"committed, but git push failed: {push.stderr.strip()}")
            return SyncResult(True, True, f"committed and pushed to {remote}")
        except subprocess.TimeoutExpired:
            return SyncResult(False, False, "git did not finish in time")

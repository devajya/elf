"""Runner: run one part of a solution on some input data, on this machine."""

from __future__ import annotations

import asyncio
import codecs
import json
import os
import signal
import tempfile
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

HARNESS = Path(__file__).resolve().parent.parent / "harness.py"

# emit(stream, text): stream is "stdout" or "stderr".
Emit = Callable[[str, str], Awaitable[None]]


@dataclass
class RunResult:
    answer: str | None
    seconds: float | None
    error: str | None
    exit_code: int | None
    timed_out: bool = False
    truncated: bool = False

    def to_json(self) -> dict:
        return asdict(self)


class Runner(Protocol):
    async def run(self, solution: Path, part: int, data: str, emit: Emit) -> RunResult: ...


def _kill(proc: asyncio.subprocess.Process) -> None:
    if proc.returncode is not None:
        return
    try:
        # The process has its own session, so this also stops its child processes.
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


class PythonRunner:
    def __init__(self, python: str = "python3", timeout: float = 60.0, max_output: int = 1_000_000) -> None:
        self.python = python
        self.timeout = timeout
        self.max_output = max_output

    async def run(self, solution: Path, part: int, data: str, emit: Emit) -> RunResult:
        solution = solution.resolve()  # the process starts in the solution folder
        with tempfile.TemporaryDirectory(prefix="elf-run-") as tmp:
            input_file = Path(tmp) / "input.txt"
            result_file = Path(tmp) / "result.json"
            input_file.write_text(data, encoding="utf-8")
            proc = await asyncio.create_subprocess_exec(
                self.python, "-u", str(HARNESS), str(solution), str(part), str(input_file), str(result_file),
                cwd=solution.parent,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                start_new_session=True,
            )  # fmt: skip
            sent = 0
            truncated = False

            async def pump(stream: asyncio.StreamReader, name: str) -> None:
                nonlocal sent, truncated
                decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
                while chunk := await stream.read(4096):
                    if sent >= self.max_output:
                        truncated = True  # read on, so the process does not block on a full pipe
                        continue
                    sent += len(chunk)
                    if text := decoder.decode(chunk):
                        await emit(name, text)

            timed_out = False
            try:
                await asyncio.wait_for(asyncio.gather(pump(proc.stdout, "stdout"), pump(proc.stderr, "stderr"), proc.wait()), self.timeout)
            except TimeoutError:
                timed_out = True
            finally:
                _kill(proc)
                await proc.wait()

            if timed_out:
                return RunResult(None, None, f"stopped after the time limit of {self.timeout:g} s", proc.returncode, timed_out=True, truncated=truncated)
            try:
                raw = json.loads(result_file.read_text(encoding="utf-8"))
            except (FileNotFoundError, ValueError):
                raw = {"answer": None, "seconds": None, "error": f"the process stopped with exit code {proc.returncode}"}
            return RunResult(raw["answer"], raw["seconds"], raw["error"], proc.returncode, truncated=truncated)

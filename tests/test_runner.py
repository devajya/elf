import asyncio
import sys
import textwrap
import time

import pytest

from elf.adapters.runner import PythonRunner


def solution(tmp_path, code: str):
    path = tmp_path / "solution.py"
    path.write_text(textwrap.dedent(code))
    return path


def run(path, part=1, data="1\n2\n3\n", timeout=10.0, max_output=1_000_000):
    out: list[tuple[str, str]] = []

    async def emit(stream, text):
        out.append((stream, text))

    runner = PythonRunner(sys.executable, timeout=timeout, max_output=max_output)
    result = asyncio.run(runner.run(path, part, data, emit))
    joined = {s: "".join(t for st, t in out if st == s) for s in ("stdout", "stderr")}
    return result, joined


def test_answer_is_separate_from_print_output(tmp_path):
    path = solution(tmp_path, """
        def part1(data):
            print("debug", len(data))
            return sum(map(int, data.split()))
        """)
    result, out = run(path)
    assert result.answer == "6" and result.error is None and result.exit_code == 0
    assert result.seconds is not None and result.seconds >= 0
    assert out["stdout"] == "debug 5\n"  # the trailing newline of the input is removed


def test_none_means_no_answer(tmp_path):
    result, _ = run(solution(tmp_path, "def part1(data):\n    ...\n"))
    assert result.answer is None and result.error is None


def test_exception_gives_a_short_traceback(tmp_path):
    path = solution(tmp_path, """
        def part1(data):
            return 1 / 0
        """)
    result, out = run(path)
    assert result.error == "ZeroDivisionError: division by zero" and result.exit_code == 1
    assert "solution.py" in out["stderr"] and "harness.py" not in out["stderr"]


def test_missing_part_function(tmp_path):
    result, _ = run(solution(tmp_path, "def part1(data):\n    return 1\n"), part=2)
    assert result.error == "solution.py has no function part2(data)"


def test_local_imports_work(tmp_path):
    (tmp_path / "helpers.py").write_text("def double(x):\n    return 2 * x\n")
    result, _ = run(solution(tmp_path, "from helpers import double\ndef part1(data):\n    return double(21)\n"))
    assert result.answer == "42"


def test_timeout_stops_the_process(tmp_path):
    path = solution(tmp_path, "import time\ndef part1(data):\n    time.sleep(30)\n")
    start = time.monotonic()
    result, _ = run(path, timeout=1.0)
    assert result.timed_out and "time limit" in result.error
    assert time.monotonic() - start < 5


def test_large_output_is_truncated(tmp_path):
    path = solution(tmp_path, "def part1(data):\n    for i in range(50000):\n        print(i)\n    return 7\n")
    result, out = run(path, max_output=10_000)
    assert result.answer == "7" and result.truncated
    assert len(out["stdout"]) <= 10_000 + 4096


def test_cancel_stops_the_process(tmp_path):
    path = solution(tmp_path, "import time\ndef part1(data):\n    print('started', flush=True)\n    time.sleep(30)\n")

    async def main():
        started = asyncio.Event()

        async def emit(stream, text):
            started.set()

        task = asyncio.create_task(PythonRunner(sys.executable, timeout=30).run(path, 1, "", emit))
        await asyncio.wait_for(started.wait(), 10)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    start = time.monotonic()
    asyncio.run(main())
    assert time.monotonic() - start < 10


def test_relative_solution_path(tmp_path, monkeypatch):
    path = solution(tmp_path, "def part1(data):\n    return 5\n")
    monkeypatch.chdir(tmp_path.parent)
    result, _ = run(path.relative_to(tmp_path.parent))
    assert result.answer == "5"

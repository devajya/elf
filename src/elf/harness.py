"""Run part1 or part2 of a solution file. elf starts this script in a subprocess.

Usage: python harness.py SOLUTION PART INPUT_FILE RESULT_FILE

The script uses the standard library only, so any Python 3 can run it. It writes the
answer to RESULT_FILE as JSON, so print() output in the solution never mixes with the
answer. A part that returns None has no answer yet.
"""

import importlib.util
import json
import sys
import time
import traceback
from pathlib import Path


def _user_traceback(err: BaseException) -> None:
    # Remove the harness and importlib frames, so the traceback starts in solution.py.
    tb = err.__traceback__
    while tb is not None:
        name = tb.tb_frame.f_code.co_filename
        if name != __file__ and not name.startswith("<frozen"):
            break
        tb = tb.tb_next
    traceback.print_exception(type(err), err, tb)


def main(argv: list[str]) -> int:
    solution, part, input_file, result_file = argv
    path = Path(solution).resolve()
    sys.path.insert(0, str(path.parent))
    sys.argv = [str(path)]
    data = Path(input_file).read_text(encoding="utf-8").rstrip("\r\n")
    result: dict = {"answer": None, "seconds": None, "error": None}
    code = 0
    try:
        spec = importlib.util.spec_from_file_location("solution", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        fn = getattr(module, f"part{part}", None)
        if not callable(fn):
            result["error"] = f"solution.py has no function part{part}(data)"
            code = 2
        else:
            start = time.perf_counter()
            value = fn(data)
            result["seconds"] = time.perf_counter() - start
            result["answer"] = None if value is None else str(value)
    except Exception as err:
        sys.stdout.flush()
        _user_traceback(err)
        result["error"] = f"{type(err).__name__}: {err}"
        code = 1
    sys.stdout.flush()
    Path(result_file).write_text(json.dumps(result), encoding="utf-8")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

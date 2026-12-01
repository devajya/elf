import tomllib

from elf.adapters.puzzle import TestCase
from elf.workspace import Workspace
from tests.conftest import PORT

WS = f"ws://localhost:{PORT}/api/run"

TESTS = [
    {"part": 1, "input": "3\n1\n4\n1\n5", "expected": "14"},
    {"part": 1, "input": "1\n1", "expected": "3"},  # wrong on purpose
    {"part": 2, "input": "3\n1\n4\n1\n5", "expected": "52"},
]


def test_tests_round_trip_through_toml(tmp_path):
    ws = Workspace(tmp_path, 2026)
    cases = [TestCase(1, 'a "quoted" line\n\ttab\n\nend\n', "x"), TestCase(2, "", "0"), TestCase(1, "'''\"\"\"", "y")]
    ws.write_tests(1, cases)
    assert ws.read_tests(1) == cases
    assert "[[test]]" in ws.tests_path(1).read_text()


def test_put_and_get_tests(client, config):
    assert client.get("/api/days/1/tests").json() == {"tests": []}
    assert client.put("/api/days/1/tests", json={"tests": TESTS}).json() == {"tests": TESTS}
    assert client.get("/api/days/1/tests").json() == {"tests": TESTS}
    raw = tomllib.loads((config.workspace / "2026" / "day01" / "tests.toml").read_text())
    assert raw["test"][0]["expected"] == "14"


def test_bad_part_is_refused(client):
    assert client.put("/api/days/1/tests", json={"tests": [{"part": 3, "input": "", "expected": ""}]}).status_code == 422


def test_import_examples_adds_only_new_ones(client):
    first = client.post("/api/days/1/tests/import").json()
    assert first["added"] == 2 and len(first["tests"]) == 2
    again = client.post("/api/days/1/tests/import").json()
    assert again["added"] == 0 and len(again["tests"]) == 2


def test_run_tests_reports_pass_and_fail(client):
    client.put("/api/days/1/solution", json={"code": "def part1(data):\n    return sum(map(int, data.split()))\n"})
    client.put("/api/days/1/tests", json={"tests": TESTS})
    with client.websocket_connect(WS) as ws:
        ws.send_json({"action": "run", "day": 1, "part": 1, "mode": "tests"})
        events = []
        while (e := ws.receive_json())["type"] != "done":
            events.append(e)
    outcomes = [(e["index"], e["passed"], e["actual"]) for e in events if e["type"] == "test"]
    assert outcomes == [(1, True, "14"), (2, False, "2")]
    assert events[-1] == {"type": "tests_done", "passed": 1, "total": 2}


def test_run_tests_without_tests_gives_an_error(client):
    with client.websocket_connect(WS) as ws:
        ws.send_json({"action": "run", "day": 1, "part": 2, "mode": "tests"})
        e = ws.receive_json()
    assert e["type"] == "error" and "no tests for part 2" in e["detail"]

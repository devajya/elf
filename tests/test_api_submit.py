import subprocess

from elf.adapters.fake import demo_answers


def log(config) -> list[str]:
    out = subprocess.run(["git", "log", "--format=%s"], cwd=config.workspace, capture_output=True, text=True)
    return out.stdout.split("\n")[:-1] if out.returncode == 0 else []


def test_wrong_answer_is_not_synced(client, config, source):
    client.get("/api/days/1/solution")
    data = client.post("/api/days/1/submit", json={"part": 1, "answer": "1"}).json()
    assert data["result"]["status"] == "wrong" and "too low" in data["result"]["message"]
    assert data["sync"] is None and log(config) == []


def test_correct_answer_is_synced_and_shows_part_two(client, config):
    client.get("/api/days/1/solution")
    data = client.post("/api/days/1/submit", json={"part": 1, "answer": demo_answers(1)[1]}).json()
    assert data["result"]["status"] == "correct"
    assert data["sync"]["committed"] and log(config) == ["solve 2026 day 01 part 1"]
    assert data["day"]["solved"] == [1] and len(data["day"]["articles"]) == 2

    client.put("/api/days/1/solution", json={"code": "def part2(data):\n    return 0\n"})
    data = client.post("/api/days/1/submit", json={"part": 2, "answer": demo_answers(1)[2]}).json()
    assert data["result"]["status"] == "correct" and data["day"]["solved"] == [1, 2]
    assert log(config)[0] == "solve 2026 day 01 part 2"


def test_part_two_before_part_one_is_refused(client, source):
    resp = client.post("/api/days/1/submit", json={"part": 2, "answer": "5"})
    assert resp.status_code == 400 and resp.json()["detail"] == "solve part 1 first"
    assert source.requests == []


def test_refresh_syncs_parts_solved_on_the_site(client, config, source):
    client.get("/api/days/2/solution")
    source.site_solved[2] = {1}
    data = client.post("/api/days/2/refresh").json()
    assert data["solved"] == [1]
    assert data["sync"]["committed"]
    assert log(config) == ["solve 2026 day 02 part 1 (submitted on the AoC site)"]

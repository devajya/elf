def test_new_day_gets_the_template(client, config):
    data = client.get("/api/days/2/solution").json()
    assert "def part1(data: str):" in data["code"] and "def part2(data: str):" in data["code"]
    path = config.workspace / "2026" / "day02" / "solution.py"
    assert data["path"] == str(path) and path.read_text() == data["code"]


def test_save_and_read_back(client, config):
    assert client.put("/api/days/1/solution", json={"code": "x = 1\n"}).json() == {"ok": True}
    assert client.get("/api/days/1/solution").json()["code"] == "x = 1\n"
    assert not list((config.workspace / "2026" / "day01").glob(".solution.py.*"))  # no temp files


def test_locked_day_cannot_be_written(client, config):
    assert client.put("/api/days/4/solution", json={"code": "x"}).status_code == 423
    assert client.get("/api/days/4/solution").status_code == 423
    assert not (config.workspace / "2026" / "day04").exists()


def test_workspace_gitignore_keeps_puzzle_data_out(client, config):
    ignore = (config.workspace / ".gitignore").read_text()
    assert "input.txt" in ignore and "tests.toml" in ignore

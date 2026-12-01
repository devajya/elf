from elf.adapters.fake import demo_input


def test_day_page(client):
    data = client.get("/api/days/2").json()
    assert data["title"] == "Sleigh Ballast"
    assert len(data["articles"]) == 1 and data["solved"] == []
    assert data["url"] == "https://adventofcode.com/2026/day/2"


def test_input(client):
    assert client.get("/api/days/2/input").json() == {"input": demo_input(2)}


def test_locked_day_gives_423(client):
    resp = client.get("/api/days/4")
    assert resp.status_code == 423
    assert "not unlocked" in resp.json()["detail"]


def test_refresh_finds_parts_solved_on_the_site(client, source):
    source.site_solved[1] = {1}
    data = client.post("/api/days/1/refresh").json()
    assert data["solved"] == [1] and len(data["articles"]) == 2
    again = client.post("/api/days/1/refresh")
    assert again.status_code == 429 and "Retry-After" in again.headers


def test_calendar_shows_stars(client, source):
    source.solved[1] = {1, 2}
    source.solved[2] = {1}
    days = client.get("/api/calendar").json()["days"]
    assert [(d["state"], d["stars"]) for d in days[:3]] == [("solved", 2), ("open", 1), ("open", 0)]

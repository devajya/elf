from fastapi.testclient import TestClient

from tests.conftest import PORT


def test_health(client):
    assert client.get("/api/health").json() == {"app": "elf", "year": 2026}


def test_calendar_states(client):
    data = client.get("/api/calendar").json()
    assert data["year"] == 2026 and data["today"] == 3
    states = [d["state"] for d in data["days"]]
    assert states[:3] == ["open"] * 3
    assert states[3:] == ["locked"] * 9


def test_foreign_host_is_refused(client):
    other = TestClient(client.app, base_url="http://evil.example")
    assert other.get("/api/health").status_code == 403


def test_foreign_origin_is_refused(client):
    resp = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert resp.status_code == 403
    ok = client.get("/api/health", headers={"Origin": f"http://localhost:{PORT}"})
    assert ok.status_code == 200

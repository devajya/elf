from elf.adapters.fake import demo_answers
from tests.conftest import PORT

WS = f"ws://localhost:{PORT}/api/run"

SOLUTION = """
def part1(data):
    print("summing")
    return sum(map(int, data.split()))
"""


def collect(ws) -> list[dict]:
    events = []
    while True:
        event = ws.receive_json()
        events.append(event)
        if event["type"] == "done":
            return events


def test_run_streams_output_then_the_result(client):
    client.put("/api/days/1/solution", json={"code": SOLUTION})
    with client.websocket_connect(WS) as ws:
        ws.send_json({"action": "run", "day": 1, "part": 1})
        events = collect(ws)
    kinds = [e["type"] for e in events]
    assert kinds[0] == "start" and kinds[-2:] == ["result", "done"]
    assert "summing" in "".join(e["data"] for e in events if e["type"] == "output")
    assert events[-2]["answer"] == demo_answers(1)[1]


def test_run_on_a_locked_day_gives_an_error(client):
    with client.websocket_connect(WS) as ws:
        ws.send_json({"action": "run", "day": 5, "part": 1})
        events = collect(ws)
    assert events[0] == {"type": "error", "detail": "day 5 is not unlocked yet"}


def test_stop_ends_a_long_run(client):
    client.put("/api/days/1/solution", json={"code": "import time\ndef part1(data):\n    print('go', flush=True)\n    time.sleep(30)\n"})
    with client.websocket_connect(WS) as ws:
        ws.send_json({"action": "run", "day": 1, "part": 1})
        assert ws.receive_json()["type"] == "start"
        assert ws.receive_json()["type"] == "output"
        ws.send_json({"action": "stop"})
        assert ws.receive_json() == {"type": "done", "stopped": True}


def test_websocket_from_another_site_is_refused(client):
    import pytest
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(WS, headers={"Origin": "https://evil.example"}) as ws:
            ws.receive_json()


def test_websocket_with_a_foreign_host_is_refused(client):
    import pytest
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("ws://testserver/api/run") as ws:
            ws.receive_json()

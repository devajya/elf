import threading

import pytest

from elf.adapters.fake import FakeSource, demo_answers
from elf.adapters.puzzle import Busy, Locked, PolicySource, SourceError, TooSoon
from tests.conftest import NOW


class Clock:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


@pytest.fixture
def mono() -> Clock:
    return Clock()


@pytest.fixture
def policy(source: FakeSource, mono: Clock) -> PolicySource:
    return PolicySource(source, 2026, 12, lambda: NOW, monotonic=mono)


def test_locked_and_unknown_days_send_no_request(policy, source):
    for call in (policy.page, policy.input, policy.refresh, policy.examples):
        with pytest.raises(Locked):
            call(4)
        with pytest.raises(Locked):
            call(13)
    with pytest.raises(Locked):
        policy.submit(4, 1, "1")
    assert source.requests == []
    assert policy.solved_parts(4) == set()


def test_refresh_is_limited_for_each_day(policy, source, mono):
    policy.refresh(1)
    with pytest.raises(TooSoon) as err:
        policy.refresh(1)
    assert 0 < err.value.retry_after <= 60
    policy.refresh(2)  # another day has its own limit
    mono.t += 60
    policy.refresh(1)
    assert source.requests == ["page 1", "page 2", "page 1"]


def test_submit_checks_before_it_sends(policy, source):
    with pytest.raises(SourceError, match="empty"):
        policy.submit(1, 1, "  ")
    with pytest.raises(SourceError, match="empty"):
        policy.submit(1, 1, "None")
    with pytest.raises(SourceError, match="part 1 first"):
        policy.submit(1, 2, "5")
    assert source.requests == []
    assert policy.submit(1, 1, f" {demo_answers(1)[1]} ").status == "correct"


def test_only_one_submit_at_a_time(source, mono):
    gate = threading.Event()
    entered = threading.Event()

    class Slow(FakeSource):
        def submit(self, day, part, answer):
            entered.set()
            gate.wait(5)
            return super().submit(day, part, answer)

    policy = PolicySource(Slow(), 2026, 12, lambda: NOW, monotonic=mono)
    t = threading.Thread(target=policy.submit, args=(1, 1, "1"))
    t.start()
    entered.wait(5)
    with pytest.raises(Busy):
        policy.submit(1, 1, "2")
    gate.set()
    t.join()

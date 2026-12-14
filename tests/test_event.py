from datetime import datetime, timedelta, timezone

import pytest

from elf.calendar import unlock_time
from elf.event import EventDays

UTC = timezone.utc


class Probe:
    def __init__(self, posted=lambda day: day <= 12) -> None:
        self.posted = posted
        self.calls: list[int] = []

    def is_posted(self, year, day):
        self.calls.append(day)
        return self.posted(day)


class Clock:
    def __init__(self, now: datetime) -> None:
        self.now = now
        self.wall = 1000.0

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def path(tmp_path):
    return tmp_path / ".elf" / "days.json"


def make(path, probe, clock) -> EventDays:
    return EventDays(2026, probe, path, clock, wall=lambda: clock.wall)


def test_no_check_before_the_first_unlock(path):
    probe, clock = Probe(), Clock(datetime(2026, 11, 30, tzinfo=UTC))
    ev = make(path, probe, clock)
    assert ev.known() == 0 and ev.next_day() == 1 and not ev.is_open(1)
    assert probe.calls == []


def test_one_request_opens_all_unlocked_days(path):
    probe, clock = Probe(), Clock(datetime(2026, 12, 3, 12, tzinfo=UTC))
    ev = make(path, probe, clock)
    assert ev.known() == 3 and ev.next_day() == 4
    assert ev.is_open(3) and not ev.is_open(4)
    ev.known()
    make(path, probe, clock).known()  # a restart reads the state file
    assert probe.calls == [3]
    clock.now = unlock_time(2026, 4) + timedelta(seconds=5)
    assert ev.known() == 4 and probe.calls == [3, 4]
    clock.now = unlock_time(2026, 9) + timedelta(hours=5)  # 5 days away
    assert ev.known() == 9 and probe.calls == [3, 4, 9]


def test_a_missing_day_stops_the_checks_forever(path):
    probe, clock = Probe(), Clock(unlock_time(2026, 13) + timedelta(hours=2))
    ev = make(path, probe, clock)
    assert ev.known() == 12 and ev.next_day() is None and ev.state().stopped
    clock.now = unlock_time(2026, 20)
    ev.known()
    assert probe.calls == [13, 6, 9, 11, 12]  # binary search below the missing day


def test_ctrl_c_keeps_the_days_found_before_it(path):
    def posted(day):
        if day == 11:
            raise KeyboardInterrupt
        return day <= 12

    clock = Clock(unlock_time(2026, 13) + timedelta(hours=2))
    with pytest.raises(KeyboardInterrupt):
        make(path, Probe(posted), clock).known()
    probe = Probe()
    assert make(path, probe, clock).known() == 12
    assert probe.calls == [13, 11, 12]  # days 1 to 9 are not checked again


def test_not_posted_in_the_first_hour_is_tried_again(path):
    # For example, a local clock that is a few seconds early.
    posted = {"ok": False}
    probe = Probe(lambda day: posted["ok"])
    clock = Clock(unlock_time(2026, 1) + timedelta(seconds=1))
    ev = make(path, probe, clock)
    assert ev.known() == 0 and not ev.state().stopped and ev.next_day() == 1
    ev.known()
    assert probe.calls == [1]  # not again before the retry time
    clock.wall += 61
    posted["ok"] = True
    assert ev.known() == 1


def test_not_posted_in_the_first_hour_still_opens_the_days_before_it(path):
    probe = Probe(lambda day: day <= 2)
    clock = Clock(unlock_time(2026, 3) + timedelta(seconds=1))
    ev = make(path, probe, clock)
    assert ev.known() == 2 and not ev.state().stopped and ev.next_day() == 3


def test_network_error_is_tried_again_later(path):
    answers = iter([None, True])
    probe = Probe(lambda day: next(answers) if day == 1 else False)
    clock = Clock(unlock_time(2026, 1) + timedelta(hours=5))
    ev = make(path, probe, clock)
    assert ev.known() == 0 and not ev.state().stopped
    clock.wall += 61
    assert ev.known() == 1


def test_never_more_than_25_days(path):
    probe, clock = Probe(lambda day: True), Clock(datetime(2027, 1, 10, tzinfo=UTC))
    ev = make(path, probe, clock)
    assert ev.known() == 25 and ev.next_day() is None and max(probe.calls) == 25

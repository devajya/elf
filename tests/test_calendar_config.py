from datetime import datetime, timedelta, timezone

import pytest

from elf.calendar import is_unlocked, latest_open_day, unlock_time
from elf.config import load_config


def test_day_unlocks_at_midnight_new_york():
    assert unlock_time(2026, 1) == datetime(2026, 12, 1, 5, 0, tzinfo=timezone.utc)
    t = unlock_time(2026, 1)
    assert not is_unlocked(2026, 1, t - timedelta(seconds=1))
    assert is_unlocked(2026, 1, t)


def test_latest_open_day():
    assert latest_open_day(2026, 12, datetime(2026, 11, 30, tzinfo=timezone.utc)) is None
    assert latest_open_day(2026, 12, datetime(2026, 12, 3, 12, tzinfo=timezone.utc)) == 3
    assert latest_open_day(2026, 12, datetime(2027, 1, 5, tzinfo=timezone.utc)) == 12


def test_config_defaults_to_this_year_in_december(tmp_path):
    cfg = load_config(tmp_path / "missing.toml", now=datetime(2026, 12, 2, tzinfo=timezone.utc))
    assert cfg.year == 2026 and cfg.days == 12 and cfg.port == 8125


def test_config_defaults_to_last_year_before_december(tmp_path):
    cfg = load_config(tmp_path / "missing.toml", now=datetime(2026, 6, 1, tzinfo=timezone.utc))
    assert cfg.year == 2025


def test_config_file_overrides(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('year = 2024\ndays = 25\nworkspace = "~/x"\n')
    cfg = load_config(path)
    assert (cfg.year, cfg.days) == (2024, 25)
    assert not str(cfg.workspace).startswith("~")


def test_config_unknown_key_is_an_error(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text("colour = 'red'\n")
    with pytest.raises(ValueError, match="colour"):
        load_config(path)

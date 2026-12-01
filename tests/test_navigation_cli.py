from datetime import datetime, timezone

from typer.testing import CliRunner

from elf import cli
from elf.navigation import next_path, today_path
from tests.conftest import NOW

BEFORE = datetime(2026, 11, 30, tzinfo=timezone.utc)


def test_today_path():
    assert today_path(2026, 12, NOW) == "day/3"
    assert today_path(2026, 12, BEFORE) == ""


def test_next_path_goes_to_the_first_unsolved_part():
    solved = {3: set()}
    assert next_path(2026, 12, NOW, lambda d: solved[d]) == "day/3/1"
    solved[3] = {1}
    assert next_path(2026, 12, NOW, lambda d: solved[d]) == "day/3/2"
    solved[3] = {1, 2}
    assert next_path(2026, 12, NOW, lambda d: solved[d]) == "day/3"
    assert next_path(2026, 12, BEFORE, lambda d: set()) == ""


def test_redirect_to_the_hash_route(client):
    resp = client.get("/day/3/2", follow_redirects=False)
    assert resp.status_code == 307 and resp.headers["location"] == "/#/day/3/2"
    assert client.get("/day/3", follow_redirects=False).headers["location"] == "/#/day/3"


def test_cli_commands_open_the_right_path(monkeypatch, tmp_path):
    opened = []
    monkeypatch.setenv("ELF_CONFIG", str(tmp_path / "none.toml"))
    monkeypatch.setenv("ELF_NOW", NOW.isoformat())
    monkeypatch.setenv("ELF_DEMO", "1")
    monkeypatch.setattr(cli, "serve", lambda cfg, path, no_open: opened.append(path))
    runner = CliRunner()
    assert runner.invoke(cli.app, []).exit_code == 0
    assert runner.invoke(cli.app, ["next"]).exit_code == 0
    assert runner.invoke(cli.app, ["day", "2"]).exit_code == 0
    assert opened == ["day/3", "day/3/1", "day/2"]


def test_login_saves_the_token_privately(monkeypatch, tmp_path):
    import aocd.models

    monkeypatch.setattr(aocd.models, "AOCD_CONFIG_DIR", tmp_path)
    result = CliRunner().invoke(cli.app, ["login", "--token", " abc123 ", "--no-check"])
    assert result.exit_code == 0, result.output
    path = tmp_path / "token"
    assert path.read_text() == "abc123\n"
    assert oct(path.stat().st_mode & 0o777) == "0o600"

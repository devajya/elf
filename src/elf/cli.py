"""The `elf` command."""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Annotated

import typer

from .adapters.launcher import DefaultBrowser, Launcher, NoBrowser
from .calendar import now_utc
from .config import Config, load_config
from .navigation import next_path, today_path

app = typer.Typer(add_completion=False, help="A Christmas workspace for Advent of Code.")

NoOpen = Annotated[bool, typer.Option("--no-open", help="Do not open the browser.")]


def base_url(cfg: Config) -> str:
    return f"http://localhost:{cfg.port}"


def server_is_active(cfg: Config) -> bool:
    """True if an elf server for the same year already listens on the port."""
    try:
        with urllib.request.urlopen(f"{base_url(cfg)}/api/health", timeout=0.5) as resp:
            data = json.load(resp)
    except (urllib.error.URLError, OSError, ValueError):
        return False
    return data.get("app") == "elf" and data.get("year") == cfg.year


def _open_when_ready(cfg: Config, launcher: Launcher, url: str) -> None:
    for _ in range(100):
        if server_is_active(cfg):
            launcher.open(url)
            return
        time.sleep(0.1)


def is_demo() -> bool:
    # Offline demo puzzle. `elf demo` and the browser tests use it.
    return bool(os.environ.get("ELF_DEMO"))


def make_probe():
    if is_demo():
        from .adapters.fake import FakeProbe

        return FakeProbe()
    from .adapters.aocd_source import AocdProbe

    return AocdProbe()


def build_app(cfg: Config):
    from .adapters.puzzle import PuzzleSource
    from .server import Services, create_app

    source: PuzzleSource
    if is_demo():
        from .adapters.fake import FakeSource

        source = FakeSource()
    else:
        from .adapters.aocd_source import AocdSource

        source = AocdSource(cfg.year)
    return create_app(Services(config=cfg, source=source, probe=make_probe(), clock=clock))


def clock() -> datetime:
    # ELF_NOW fixes the clock (ISO time). The browser tests use it.
    if fixed := os.environ.get("ELF_NOW"):
        return datetime.fromisoformat(fixed)
    return now_utc()


def known_days(cfg: Config) -> int:
    """Posted days. This can send the daily check request (one time for each new day)."""
    from .server import make_event

    return make_event(cfg, make_probe(), clock).known()


def local_solved_parts(cfg: Config):
    """Read solved parts from the aocd cache. This sends no request."""
    if is_demo():
        return lambda day: set()
    from .adapters.aocd_source import AocdSource

    return AocdSource(cfg.year).solved_parts


def serve(cfg: Config, path: str, no_open: bool) -> None:
    launcher: Launcher = NoBrowser() if no_open else DefaultBrowser()
    url = f"{base_url(cfg)}/{path}"
    if server_is_active(cfg):
        launcher.open(url)
        return

    import uvicorn

    app_ = build_app(cfg)
    threading.Thread(target=_open_when_ready, args=(cfg, launcher, url), daemon=True).start()
    typer.echo(f"elf: {base_url(cfg)}  (Ctrl+C to stop)")
    uvicorn.run(app_, host="127.0.0.1", port=cfg.port, log_level="warning")


def save_token(token: str) -> Path:
    """Write the session cookie to aocd's token file, readable by this user only."""
    from aocd.models import AOCD_CONFIG_DIR

    path = AOCD_CONFIG_DIR / "token"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(mode=0o600, exist_ok=True)
    path.chmod(0o600)
    path.write_text(token.strip() + "\n", encoding="utf-8")
    return path


@app.command()
def login(
    token: Annotated[str | None, typer.Option(help="The session cookie. If you do not give it, elf asks for it.")] = None,
    check: Annotated[bool, typer.Option(help="Send one request to AoC to make sure the cookie is valid.")] = True,
) -> None:
    """Store your AoC session cookie.

    In the browser, log in to adventofcode.com, open the developer tools, and copy the
    value of the "session" cookie.
    """
    if token is None:
        token = typer.prompt("AoC session cookie", hide_input=True)
    token = token.strip()
    if not token:
        raise typer.BadParameter("the cookie is empty")
    if check:
        from aocd.exceptions import DeadTokenError
        from aocd.models import User

        from .adapters.aocd_source import set_user_agent

        set_user_agent()
        try:
            owner = User(token).id  # one request to /settings; aocd caches the result
        except DeadTokenError:
            typer.echo("AoC does not accept this cookie. Nothing was saved.", err=True)
            raise typer.Exit(1)
        typer.echo(f"Logged in as {owner.split('.')[1]}.")
    path = save_token(token)
    typer.echo(f"Saved the cookie to {path}.")


@app.command("next")
def next_part(no_open: NoOpen = False) -> None:
    """Open the first part that is not solved on the latest day."""
    cfg = load_config()
    serve(cfg, next_path(known_days(cfg), local_solved_parts(cfg)), no_open)


@app.command()
def day(number: Annotated[int, typer.Argument(min=1, max=25, help="The day to open.")], no_open: NoOpen = False) -> None:
    """Open one day."""
    serve(load_config(), f"day/{number}", no_open)


@app.command()
def demo(no_open: NoOpen = False) -> None:
    """Try elf with an offline demo puzzle. It uses its own folder and port, and never pushes."""
    os.environ["ELF_DEMO"] = "1"
    cfg = load_config()
    cfg = replace(cfg, workspace=Path(f"~/.cache/elf/demo-{cfg.year}").expanduser(), port=cfg.port + 1)
    serve(cfg, today_path(known_days(cfg)), no_open)


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context, no_open: NoOpen = False) -> None:
    """Start elf and open today's day."""
    if ctx.invoked_subcommand is None:
        cfg = load_config()
        serve(cfg, today_path(known_days(cfg)), no_open)

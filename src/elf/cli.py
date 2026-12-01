"""The `elf` command."""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from typing import Annotated

import typer

from .adapters.launcher import DefaultBrowser, Launcher, NoBrowser
from .config import Config, load_config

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


def build_app(cfg: Config):
    from .server import Services, create_app

    services = Services(config=cfg)
    # ELF_NOW fixes the clock (ISO time). The browser tests use it.
    if fixed := os.environ.get("ELF_NOW"):
        now = datetime.fromisoformat(fixed)
        services.clock = lambda: now
    return create_app(services)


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


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context, no_open: NoOpen = False) -> None:
    """Start elf and open today's day."""
    if ctx.invoked_subcommand is None:
        serve(load_config(), "", no_open)

"""User config. The file is ~/.config/elf/config.toml. All keys are optional."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, fields
from datetime import datetime
from pathlib import Path

from .calendar import AOC_TZ, now_utc

DEFAULT_PATH = Path("~/.config/elf/config.toml")


def _default_year(now: datetime) -> int:
    local = now.astimezone(AOC_TZ)
    return local.year if local.month == 12 else local.year - 1


def default_workspace(year: int) -> Path:
    return Path(f"~/advent-of-code-{year}").expanduser()


@dataclass(frozen=True)
class Config:
    year: int
    workspace: Path  # a git repo for one year: <workspace>/dayNN/solution.py
    port: int = 8125
    python: str = "python3"
    timeout: float = 60.0


def config_path() -> Path:
    return Path(os.environ.get("ELF_CONFIG", DEFAULT_PATH)).expanduser()


def load_config(path: Path | None = None, now: datetime | None = None) -> Config:
    path = path or config_path()
    values: dict = {}
    if path.is_file():
        values = tomllib.loads(path.read_text(encoding="utf-8"))
    known = {f.name for f in fields(Config)}
    unknown = sorted(set(values) - known)
    if unknown:
        raise ValueError(f"unknown keys in {path}: {', '.join(unknown)}")
    if "workspace" in values:
        values["workspace"] = Path(values["workspace"]).expanduser().resolve()
    values.setdefault("year", _default_year(now or now_utc()))
    values.setdefault("workspace", default_workspace(values["year"]))
    return Config(**values)

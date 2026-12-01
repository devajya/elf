"""FastAPI app. All state is on disk or in the adapters, so the routes stay thin."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from .calendar import is_unlocked, latest_open_day, now_utc, unlock_time
from .config import Config
from .security import LocalOnlyMiddleware, local_hosts

STATIC_DIR = Path(__file__).parent / "static"


@dataclass
class Services:
    config: Config
    clock: Callable[[], datetime] = field(default=now_utc)


def create_app(services: Services, static_dir: Path = STATIC_DIR) -> FastAPI:
    cfg = services.config
    app = FastAPI(title="elf")
    # ELF_DEV_ORIGIN permits the Vite dev server (for example localhost:5173).
    extra = [os.environ["ELF_DEV_ORIGIN"]] if os.environ.get("ELF_DEV_ORIGIN") else []
    app.add_middleware(LocalOnlyMiddleware, allowed_hosts=local_hosts(cfg.port, extra))

    @app.get("/api/health")
    def health() -> dict:
        return {"app": "elf", "year": cfg.year}

    @app.get("/api/calendar")
    def calendar() -> dict:
        now = services.clock()
        days = []
        for day in range(1, cfg.days + 1):
            days.append(
                {
                    "day": day,
                    "state": "open" if is_unlocked(cfg.year, day, now) else "locked",
                    "stars": 0,
                    "unlocks_at": unlock_time(cfg.year, day).isoformat(),
                }
            )
        return {"year": cfg.year, "today": latest_open_day(cfg.year, cfg.days, now), "days": days}

    if (static_dir / "index.html").is_file():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
    else:

        @app.get("/", response_class=HTMLResponse)
        def no_frontend() -> str:
            return "<h1>elf</h1><p>The front end is not built. Run <code>npm run build</code> in <code>web/</code>.</p>"

    return app

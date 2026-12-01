"""FastAPI app. All state is on disk or in the adapters, so the routes stay thin."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel, Field

from .adapters.puzzle import Locked, PolicySource, PuzzlePage, PuzzleSource, SourceError
from .calendar import is_unlocked, latest_open_day, now_utc, unlock_time
from .config import Config
from .security import LocalOnlyMiddleware, local_hosts
from .workspace import Workspace

STATIC_DIR = Path(__file__).parent / "static"


class SolutionBody(BaseModel):
    code: str = Field(max_length=1_000_000)


@dataclass
class Services:
    config: Config
    source: PuzzleSource
    clock: Callable[[], datetime] = field(default=now_utc)


def page_json(day: int, page: PuzzlePage, year: int) -> dict:
    return {
        "day": day,
        "title": page.title,
        "articles": page.articles,
        "solved": page.solved,
        "answers": {str(k): v for k, v in page.answers.items()},
        "url": f"https://adventofcode.com/{year}/day/{day}",
    }


def create_app(services: Services, static_dir: Path = STATIC_DIR) -> FastAPI:
    cfg = services.config
    source = PolicySource(services.source, cfg.year, cfg.days, lambda: services.clock())
    workspace = Workspace(cfg.workspace, cfg.year)
    workspace.prepare()
    app = FastAPI(title="elf")
    # ELF_DEV_ORIGIN permits the Vite dev server (for example localhost:5173).
    extra = [os.environ["ELF_DEV_ORIGIN"]] if os.environ.get("ELF_DEV_ORIGIN") else []
    app.add_middleware(LocalOnlyMiddleware, allowed_hosts=local_hosts(cfg.port, extra))

    @app.exception_handler(SourceError)
    def source_error(_: Request, err: SourceError) -> JSONResponse:
        body: dict = {"detail": str(err)}
        headers = {}
        if err.retry_after is not None:
            body["retry_after"] = round(err.retry_after)
            headers["Retry-After"] = str(round(err.retry_after))
        return JSONResponse(body, status_code=err.status, headers=headers)

    @app.get("/api/health")
    def health() -> dict:
        return {"app": "elf", "year": cfg.year}

    @app.get("/api/calendar")
    def calendar() -> dict:
        now = services.clock()
        days = []
        for day in range(1, cfg.days + 1):
            open_ = is_unlocked(cfg.year, day, now)
            stars = len(source.solved_parts(day)) if open_ else 0
            days.append(
                {
                    "day": day,
                    "state": "solved" if stars == 2 else "open" if open_ else "locked",
                    "stars": stars,
                    "unlocks_at": unlock_time(cfg.year, day).isoformat(),
                }
            )
        return {"year": cfg.year, "today": latest_open_day(cfg.year, cfg.days, now), "days": days}

    @app.get("/api/days/{day}")
    def get_day(day: int) -> dict:
        return page_json(day, source.page(day), cfg.year)

    @app.get("/api/days/{day}/input")
    def get_input(day: int) -> dict:
        return {"input": source.input(day)}

    @app.post("/api/days/{day}/refresh")
    def refresh(day: int) -> dict:
        return page_json(day, source.refresh(day), cfg.year)

    def check_open(day: int) -> None:
        if not 1 <= day <= cfg.days or not is_unlocked(cfg.year, day, services.clock()):
            raise Locked(f"day {day} is not unlocked yet")

    @app.get("/api/days/{day}/solution")
    def get_solution(day: int) -> dict:
        check_open(day)
        return {"code": workspace.read_solution(day), "path": str(workspace.solution_path(day))}

    @app.put("/api/days/{day}/solution")
    def put_solution(day: int, body: SolutionBody) -> dict:
        check_open(day)
        workspace.write_solution(day, body.code)
        return {"ok": True}

    if (static_dir / "index.html").is_file():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
    else:

        @app.get("/", response_class=HTMLResponse)
        def no_frontend() -> str:
            return "<h1>elf</h1><p>The front end is not built. Run <code>npm run build</code> in <code>web/</code>.</p>"

    return app

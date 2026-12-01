"""FastAPI app. All state is on disk or in the adapters, so the routes stay thin."""

from __future__ import annotations

import asyncio
import contextlib
import os
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .adapters.puzzle import Locked, PolicySource, PuzzlePage, PuzzleSource, SourceError, TestCase
from .adapters.runner import Emit, PythonRunner, Runner
from .adapters.sync import GitSync, SolutionSync
from .calendar import is_unlocked, now_utc, unlock_time
from .config import Config
from .event import DayProbe, EventDays
from .security import LocalOnlyMiddleware, local_hosts
from .workspace import Workspace

STATIC_DIR = Path(__file__).parent / "static"


class SolutionBody(BaseModel):
    code: str = Field(max_length=1_000_000)


class SubmitBody(BaseModel):
    part: Literal[1, 2]
    answer: str = Field(max_length=1000)


class TestItem(BaseModel):
    part: Literal[1, 2]
    input: str = Field(max_length=1_000_000)
    expected: str = Field(max_length=10_000)


class TestsBody(BaseModel):
    tests: list[TestItem] = Field(max_length=100)


def tests_json(tests: list[TestCase]) -> dict:
    return {"tests": [{"part": t.part, "input": t.input, "expected": t.expected} for t in tests]}


@dataclass
class Services:
    config: Config
    source: PuzzleSource
    probe: DayProbe
    clock: Callable[[], datetime] = field(default=now_utc)
    runner: Runner | None = None  # None: PythonRunner from the config
    sync: SolutionSync | None = None  # None: GitSync in the workspace


def make_event(cfg: Config, probe: DayProbe, clock: Callable[[], datetime]) -> EventDays:
    return EventDays(cfg.year, probe, Workspace(cfg.workspace, cfg.year).state_dir / "days.json", clock)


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
    workspace = Workspace(cfg.workspace, cfg.year)
    workspace.prepare()
    event = make_event(cfg, services.probe, lambda: services.clock())
    source = PolicySource(services.source, event.is_open)
    runner = services.runner or PythonRunner(cfg.python, cfg.timeout)
    sync = services.sync or GitSync(cfg.workspace)
    sync.prepare()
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
        """The posted days, then the next day if the event can still have one."""
        known = event.known()
        days = []
        for day in range(1, known + 1):
            stars = len(source.solved_parts(day))
            days.append(
                {
                    "day": day,
                    "state": "solved" if stars == 2 else "open",
                    "stars": stars,
                    "unlocks_at": unlock_time(cfg.year, day).isoformat(),
                }
            )
        if (nxt := event.next_day()) is not None:
            # "pending": unlocked, but elf has not confirmed that the day is posted.
            state = "pending" if is_unlocked(cfg.year, nxt, services.clock()) else "locked"
            days.append({"day": nxt, "state": state, "stars": 0, "unlocks_at": unlock_time(cfg.year, nxt).isoformat()})
        return {"year": cfg.year, "today": known or None, "complete": nxt is None, "days": days}

    @app.get("/api/days/{day}")
    def get_day(day: int) -> dict:
        return page_json(day, source.page(day), cfg.year)

    @app.get("/api/days/{day}/input")
    def get_input(day: int) -> dict:
        return {"input": source.input(day)}

    def sync_parts(day: int, parts: list[int], note: str = "") -> dict | None:
        if not parts:
            return None
        names = " and ".join(f"part {p}" for p in parts)
        message = f"solve {cfg.year} day {day:02d} {names}{note}"
        return sync.sync([workspace.day_dir(day)], message).to_json()

    @app.post("/api/days/{day}/refresh")
    def refresh(day: int) -> dict:
        before = source.solved_parts(day)
        page = source.refresh(day)
        new = sorted(set(page.solved) - before)
        return {**page_json(day, page, cfg.year), "sync": sync_parts(day, new, " (submitted on the AoC site)")}

    @app.post("/api/days/{day}/submit")
    def submit(day: int, body: SubmitBody) -> dict:
        result = source.submit(day, body.part, body.answer)
        synced = sync_parts(day, [body.part]) if result.status == "correct" else None
        # After a correct part 1, page() gets the part 2 text (one request).
        return {
            "result": {"status": result.status, "message": result.message},
            "sync": synced,
            "day": page_json(day, source.page(day), cfg.year),
        }

    def check_open(day: int) -> None:
        if not event.is_open(day):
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

    @app.get("/api/days/{day}/tests")
    def get_tests(day: int) -> dict:
        check_open(day)
        return tests_json(workspace.read_tests(day))

    @app.put("/api/days/{day}/tests")
    def put_tests(day: int, body: TestsBody) -> dict:
        check_open(day)
        tests = [TestCase(t.part, t.input, t.expected) for t in body.tests]
        workspace.write_tests(day, tests)
        return tests_json(tests)

    @app.post("/api/days/{day}/tests/import")
    def import_examples(day: int) -> dict:
        """Add the examples that the aocd parser finds in the cached puzzle page."""
        tests = workspace.read_tests(day)
        known = {(t.part, t.input, t.expected) for t in tests}
        found = source.examples(day)
        new = [t for t in found if (t.part, t.input, t.expected) not in known]
        if new:
            workspace.write_tests(day, tests + new)
        return {**tests_json(tests + new), "added": len(new), "found": len(found)}

    async def run_tests(day: int, part: int, emit: Emit, send: Callable[[dict], Awaitable[None]]) -> tuple[int, int]:
        cases = [t for t in workspace.read_tests(day) if t.part == part]
        if not cases:
            raise SourceError(f"there are no tests for part {part}: add one in the tests tab")
        passed = 0
        for i, case in enumerate(cases, 1):
            await send({"type": "start", "label": f"part {part}, test {i} of {len(cases)}"})
            result = await runner.run(workspace.solution_path(day), part, case.input, emit)
            ok = result.error is None and result.answer is not None and result.answer.strip() == case.expected.strip()
            passed += ok
            await send(
                {"type": "test", "index": i, "passed": ok, "expected": case.expected, "actual": result.answer, "error": result.error}
            )
        return passed, len(cases)

    async def execute(ws: WebSocket, msg: dict) -> None:
        """Run one request from the page and stream the events back."""

        async def emit(stream: str, text: str) -> None:
            await ws.send_json({"type": "output", "stream": stream, "data": text})

        try:
            day, part = int(msg["day"]), int(msg["part"])
            if part not in (1, 2):
                raise SourceError("part must be 1 or 2")
            await run_in_threadpool(check_open, day)  # can send the daily check request
            workspace.read_solution(day)  # makes the file from the template if necessary
            if msg.get("mode") == "tests":
                passed, total = await run_tests(day, part, emit, ws.send_json)
                await ws.send_json({"type": "tests_done", "passed": passed, "total": total})
            else:
                data = await run_in_threadpool(source.input, day)
                await ws.send_json({"type": "start", "label": f"part {part} on input.txt"})
                result = await runner.run(workspace.solution_path(day), part, data, emit)
                await ws.send_json({"type": "result", **result.to_json()})
            await ws.send_json({"type": "done", "stopped": False})
        except SourceError as err:
            await ws.send_json({"type": "error", "detail": str(err)})
            await ws.send_json({"type": "done", "stopped": False})
        except asyncio.CancelledError:
            with contextlib.suppress(Exception):
                await ws.send_json({"type": "done", "stopped": True})
            raise

    @app.websocket("/api/run")
    async def run_socket(ws: WebSocket) -> None:
        await ws.accept()
        task: asyncio.Task | None = None
        try:
            while True:
                msg = await ws.receive_json()
                if msg.get("action") == "run":
                    if task and not task.done():
                        await ws.send_json({"type": "error", "detail": "a run is already in progress"})
                        continue
                    task = asyncio.create_task(execute(ws, msg))
                elif msg.get("action") == "stop" and task:
                    task.cancel()
        except WebSocketDisconnect:
            pass
        finally:
            if task and not task.done():
                task.cancel()
                with contextlib.suppress(BaseException):
                    await task

    # The CLI opens /day/N/P. A redirect to the hash route is safer than a URL with "#",
    # because some launchers (for example on Windows) can drop the fragment.
    @app.get("/day/{day}")
    @app.get("/day/{day}/{part}")
    def go_to_day(day: int, part: int | None = None) -> RedirectResponse:
        suffix = f"/{part}" if part in (1, 2) else ""
        return RedirectResponse(f"/#/day/{day}{suffix}")

    if (static_dir / "index.html").is_file():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
    else:

        @app.get("/", response_class=HTMLResponse)
        def no_frontend() -> str:
            return "<h1>elf</h1><p>The front end is not built. Run <code>npm run build</code> in <code>web/</code>.</p>"

    return app

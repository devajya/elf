from __future__ import annotations

from datetime import datetime, timezone
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from elf.adapters.fake import FakeSource
from elf.config import Config
from elf.server import Services, create_app

PORT = 8125
# Day 3 of 2026 is open, day 4 is locked (Dec 4 05:00 UTC).
NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def config(tmp_path: Path) -> Config:
    return Config(year=2026, days=12, workspace=tmp_path / "ws", port=PORT, timeout=5.0, python=sys.executable)


@pytest.fixture
def source() -> FakeSource:
    return FakeSource()


@pytest.fixture
def services(config: Config, source: FakeSource) -> Services:
    return Services(config=config, source=source, clock=lambda: NOW)


@pytest.fixture
def client(services: Services, tmp_path: Path) -> TestClient:
    app = create_app(services, static_dir=tmp_path / "no-static")
    return TestClient(app, base_url=f"http://localhost:{PORT}")

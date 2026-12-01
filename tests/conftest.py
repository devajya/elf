from __future__ import annotations

from datetime import datetime, timezone
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from elf.adapters.fake import FakeProbe, FakeSource
from elf.config import Config
from elf.server import Services, create_app

PORT = 8125
# Days 1-3 of 2026 are open, day 4 is locked (Dec 4 05:00 UTC). The fake probe posts 12 days.
NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def config(tmp_path: Path) -> Config:
    return Config(year=2026, workspace=tmp_path / "ws", port=PORT, timeout=5.0, python=sys.executable)


@pytest.fixture
def source() -> FakeSource:
    return FakeSource()


@pytest.fixture
def services(config: Config, source: FakeSource) -> Services:
    return Services(config=config, source=source, probe=FakeProbe(), clock=lambda: NOW)


@pytest.fixture
def client(services: Services, tmp_path: Path) -> TestClient:
    app = create_app(services, static_dir=tmp_path / "no-static")
    return TestClient(app, base_url=f"http://localhost:{PORT}")


GIT_ENV = {
    # Do not use the global git config (for example commit signing) in tests.
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Test Elf",
    "GIT_AUTHOR_EMAIL": "elf@example.invalid",
    "GIT_COMMITTER_NAME": "Test Elf",
    "GIT_COMMITTER_EMAIL": "elf@example.invalid",
}


@pytest.fixture(autouse=True)
def isolated_git(monkeypatch):
    for k, v in GIT_ENV.items():
        monkeypatch.setenv(k, v)

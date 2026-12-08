"""Shared fixtures for the browser tests: one local app server, one Chromium, and helpers.

Run:  .venv/bin/python -m pytest tests/e2e        (needs: playwright install chromium)
Results go to reports/tables/step8_*.json and screenshots to reports/figures/test_runs/e2e/ (not tracked).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.e2e.server import app_server  # noqa: E402
from tests.e2e.helpers import TABLES  # noqa: E402


def pytest_configure(config):
    config.addinivalue_line("markers", "e2e: browser test against a local app server")


@pytest.fixture(scope="session")
def server():
    with app_server() as url:
        yield url


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture(scope="session")
def results():
    """Collects numbers from every test and writes them once at the end."""
    data: dict = {}
    yield data
    TABLES.mkdir(parents=True, exist_ok=True)
    for name, value in data.items():
        (TABLES / f"step8_{name}.json").write_text(json.dumps(value, indent=1), encoding="utf-8")

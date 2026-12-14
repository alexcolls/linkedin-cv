"""E2E helpers: run the installed console script like a user would."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _command():
    script = shutil.which("linkedin-cv", path=str(Path(sys.executable).parent))
    return [script] if script else [sys.executable, "-m", "linkedin_cv.cli"]


@pytest.fixture
def cli(tmp_path):
    """Run ``linkedin-cv`` in a subprocess from an empty working directory."""

    def run(*args, timeout=180):
        env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "NO_COLOR": "1", "COLUMNS": "200"}
        return subprocess.run(
            [*_command(), "--no-banner", *map(str, args)],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    return run


@pytest.fixture(scope="module")
def browser():
    """Headless Chromium, or skip when Playwright's browser is not installed.

    Module-scoped on purpose: Playwright's sync API runs an event loop on this
    thread, which would break every asyncio test collected after it.
    """
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:  # browser binary missing / wrong revision
            pytest.skip(f"Chromium unavailable (run `playwright install chromium`): {e}")
        yield b
        b.close()

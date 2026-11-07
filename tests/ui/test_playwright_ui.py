"""Headless Chromium Playwright UI verification & desktop/mobile screenshot capture for PanelForge."""

from __future__ import annotations

import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent.parent
SCREENSHOT_DIR = ROOT / "docs" / "screenshots"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture(scope="module")
def live_server_url() -> str:
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "server.py"), "--port", str(port), "--host", "127.0.0.1"],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    base_url = f"http://127.0.0.1:{port}"
    deadline = time.time() + 18.0
    while time.time() < deadline:
        try:
            r = httpx.get(f"{base_url}/api/health", timeout=1.0)
            if r.status_code == 200:
                break
        except Exception:
            pass
        time.sleep(0.25)
    else:
        proc.terminate()
        raise RuntimeError("PanelForge server failed to start for UI tests")

    yield base_url
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except Exception:
        proc.kill()


def test_playwright_studio_journey_and_screenshots(live_server_url: str) -> None:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    console_errors: list[str] = []
    page_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))

        # 1. Load Zen Comic Studio & Default Studio Ghibli Showcase ("The Sky Pirates of Laputa's Horizon")
        page.goto(live_server_url, wait_until="networkidle")
        page.wait_for_selector(".comic-panel-slot img")
        page.wait_for_timeout(500)
        page.screenshot(path=str(SCREENSHOT_DIR / "01_studio_ghibli_zen_workspace.png"))

        # 2. Click Panel #1 to open the slide-over Panel Editor Drawer & inspect
        page.click('.comic-panel-slot[data-panel-number="1"]')
        page.wait_for_selector("#panel-editor-drawer:not(.closed)")
        page.wait_for_timeout(350)
        page.screenshot(path=str(SCREENSHOT_DIR / "02_panel_director_drawer.png"))
        page.click("#btn-close-drawer")
        page.wait_for_timeout(250)

        # 3. Open Studio Ghibli Cast & Character Portraits Modal
        page.click("#btn-open-cast-modal")
        page.wait_for_selector("#cast-modal:not(.hidden)")
        page.wait_for_timeout(400)
        page.screenshot(path=str(SCREENSHOT_DIR / "03_studio_ghibli_cast_portraits.png"))
        page.click("#btn-close-cast-modal")
        page.wait_for_timeout(200)

        # 4. Open AI Story Generator & Comic Issue Rack Modal
        page.click("#btn-open-story-modal")
        page.wait_for_selector("#story-modal:not(.hidden)")
        page.wait_for_timeout(300)
        page.screenshot(path=str(SCREENSHOT_DIR / "04_ai_story_generator_modal.png"))

        # Switch to Shonen Manga showcase from the rack
        page.click('[data-issue-id="showcase-astral-shrine"]')
        page.wait_for_timeout(500)
        page.screenshot(path=str(SCREENSHOT_DIR / "05_shonen_manga_screentone_page.png"))

        # 5. Mobile Responsive Viewport (375x812) check on default Ghibli showcase
        mobile_ctx = browser.new_context(viewport={"width": 375, "height": 812})
        mobile_page = mobile_ctx.new_page()
        mobile_page.goto(live_server_url, wait_until="networkidle")
        mobile_page.wait_for_selector(".comic-panel-slot img")
        mobile_page.wait_for_timeout(450)
        mobile_page.screenshot(path=str(SCREENSHOT_DIR / "06_mobile_responsive_studio.png"))
        mobile_ctx.close()

        browser.close()

    assert console_errors == [], f"Unexpected browser console errors: {console_errors}"
    assert page_errors == [], f"Unexpected browser page errors: {page_errors}"
    for fname in (
        "01_studio_ghibli_zen_workspace.png",
        "02_panel_director_drawer.png",
        "03_studio_ghibli_cast_portraits.png",
        "04_ai_story_generator_modal.png",
        "05_shonen_manga_screentone_page.png",
        "06_mobile_responsive_studio.png",
    ):
        shot = SCREENSHOT_DIR / fname
        assert shot.is_file() and shot.stat().st_size > 15_000, f"Missing or empty screenshot {fname}"

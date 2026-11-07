# PanelForge (`panelforge`) — Engineering & Quality Gate Report

## 1. Architecture Overview
- **Backend**: FastAPI (`panelforge/server.py`) with Pydantic v2 models (`panelforge/models.py`), multi-layer Pillow procedural comic panel & composite page renderer (`panelforge/renderer.py`), multi-agent script director (`panelforge/director.py`), standalone printable HTML/PDF exporter (`panelforge/exporter.py`), and JSON/PNG storage manager (`panelforge/storage.py`).
- **Entrypoints**:
  - `server.py` (with automatic `.venv` site-packages injection for Run Nexus compatibility on port `8092`)
  - `app.py`
  - `run.sh`
  - `scripts/selfcheck.py`

## 2. Verification & Test Suite
- **Unit Tests (`tests/unit/test_core.py`)**: Verifies catalog completeness, settings persistence, multi-page script generation, Pillow panel PNG rendering, panel beat re-rolling, full-page `1200x1650` composite PNG generation, and standalone HTML/PDF export.
- **API Smoke Tests (`tests/smoke/test_api_smoke.py`)**: Verifies `/api/health`, `/api/catalog`, `/api/issues`, `/api/issues/generate`, panel PNG serving, bubble/SFX creation, dynamic page layout switching, multi-page appending, and exports.
- **Playwright Headless Chromium UI Tests (`tests/ui/test_playwright_ui.py`)**:
  - Asserts `0` console errors and `0` uncaught page errors across the entire user journey.
  - Captures 6 real screenshots in `docs/screenshots/`:
    1. `01_studio_neon_ronin_showcase.png`
    2. `02_interactive_lettering_and_sfx.png`
    3. `03_american_superhero_halftones.png`
    4. `04_shonen_manga_speedlines.png`
    5. `05_ai_engine_settings_modal.png`
    6. `06_printable_comic_issue_export.png`

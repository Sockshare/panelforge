#!/usr/bin/env python3
"""PanelForge setup & health check script.

    python scripts/selfcheck.py
"""

from __future__ import annotations

import importlib
import os
import site
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_VENV_SP = ROOT / ".venv" / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
if _VENV_SP.is_dir() and str(_VENV_SP) not in sys.path:
    site.addsitedir(str(_VENV_SP))

OK, BAD, WARN = "✅", "❌", "⚠️ "


def line(status: str, text: str, fix: str = "") -> None:
    print(f"{status} {text}")
    if fix:
        print(f"      → {fix}")


def main() -> int:
    problems = 0
    print("\nPanelForge — Setup & Diagnostics Check\n" + "-" * 50)

    # 1. Python version
    v = sys.version_info
    if v >= (3, 10):
        line(OK, f"Python {v.major}.{v.minor}.{v.micro}")
    else:
        problems += 1
        line(BAD, f"Python {v.major}.{v.minor} is too old (need 3.10+)", "Install Python 3.10 or newer.")

    # 2. Virtualenv check
    in_venv = (sys.prefix != getattr(sys, "base_prefix", sys.prefix)) or _VENV_SP.is_dir()
    line(
        OK if in_venv else WARN,
        "Virtual environment (.venv) detected" if in_venv else "Not inside .venv",
        "" if in_venv else "Run:  source .venv/bin/activate",
    )

    # 3. Required packages
    missing = []
    for mod in ("fastapi", "uvicorn", "httpx", "PIL", "pydantic", "multipart"):
        try:
            importlib.import_module(mod)
        except ImportError:
            missing.append(mod)
    if missing:
        problems += 1
        line(BAD, f"Missing packages: {', '.join(missing)}", "Run:  uv pip install --python .venv/bin/python -r requirements.txt")
    else:
        line(OK, "All required packages installed (fastapi, uvicorn, httpx, pillow, pydantic, python-multipart)")

    # 4. App imports & Showcase Issues check
    try:
        from panelforge import __version__
        from panelforge.config import config_path, load_settings
        from panelforge.storage import ensure_showcase_issues, list_issues

        ensure_showcase_issues()
        issues = list_issues()
        assert len(issues) >= 3
        line(OK, f"PanelForge v{__version__} loaded ({len(issues)} comic issues on Rack)")
    except Exception as exc:
        problems += 1
        line(BAD, f"Failed to load PanelForge modules: {exc}")
        return 1

    # 5. Settings & AI engine
    s = load_settings()
    line(OK, f"Settings file: {config_path()} (provider={s.effective_provider()}, model={s.effective_model()})")

    # 6. Port 8092 status
    port = int(os.environ.get("PANELFORGE_PORT", "8092"))
    with socket.socket() as sock:
        busy = sock.connect_ex(("127.0.0.1", port)) == 0
    line(
        OK if not busy else WARN,
        f"Port {port} is free" if not busy else f"Port {port} is currently active / in use",
    )

    print("-" * 50)
    if problems:
        print(f"{problems} issue(s) need attention.\n")
        return 1
    print("PanelForge is ready! Start with:  ./run.sh  or  python3 server.py\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

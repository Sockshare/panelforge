"""Pytest configuration and isolated test fixtures for PanelForge."""

from __future__ import annotations

import os
import site
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_VENV_SP = ROOT / ".venv" / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
if _VENV_SP.is_dir() and str(_VENV_SP) not in sys.path:
    site.addsitedir(str(_VENV_SP))


@pytest.fixture()
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    data_dir = tmp_path / "data"
    cfg_dir = tmp_path / "config"
    monkeypatch.setenv("PANELFORGE_DATA_DIR", str(data_dir))
    monkeypatch.setenv("PANELFORGE_CONFIG_DIR", str(cfg_dir))
    return tmp_path

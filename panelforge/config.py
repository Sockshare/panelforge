"""Configuration & AI provider management for PanelForge."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

import httpx
from pydantic import BaseModel, Field

ProviderType = Literal["auto", "local", "ollama", "gemini", "openai"]
ROOT_DIR = Path(__file__).resolve().parent.parent


def _discover_workspace_gemini_key() -> str:
    for env_var in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        val = os.environ.get(env_var, "").strip()
        if val:
            return val
    candidate_env_files = [
        ROOT_DIR / ".env",
        ROOT_DIR.parent / ".env",
        ROOT_DIR.parent / "ai-coach-app" / "backend" / ".env",
    ]
    for env_file in candidate_env_files:
        if env_file.exists():
            try:
                for line in env_file.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        if k.strip() in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
                            cleaned = v.strip().strip("\"'")
                            if cleaned:
                                return cleaned
            except Exception:
                pass
    return ""


class StudioSettings(BaseModel):
    provider: ProviderType = Field(default="auto")
    ollama_url: str = Field(default="http://127.0.0.1:11434")
    ollama_model: str = Field(default="llama3.2:3b")
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-flash-lite-latest")
    openai_api_key: str = Field(default="")
    openai_model: str = Field(default="gpt-4o-mini")
    default_style: str = Field(default="ghibli_anime")
    default_layout: str = Field(default="grid_4")
    sfx_audio_enabled: bool = Field(default=True)

    def effective_gemini_key(self) -> str:
        return self.gemini_api_key.strip() or _discover_workspace_gemini_key()

    def effective_openai_key(self) -> str:
        return self.openai_api_key.strip() or os.environ.get("OPENAI_API_KEY", "").strip()

    def effective_provider(self) -> str:
        env_prov = os.environ.get("PANELFORGE_PROVIDER", "").strip().lower()
        if env_prov in ("local", "ollama", "gemini", "openai"):
            return env_prov
        if self.provider in ("local", "ollama", "gemini", "openai"):
            if self.provider == "gemini" and not self.effective_gemini_key():
                return "local"
            if self.provider == "openai" and not self.effective_openai_key():
                return "local"
            return self.provider
        # auto mode: prefer live Gemini AI or OpenAI or Ollama
        if self.effective_gemini_key():
            return "gemini"
        if self.effective_openai_key():
            return "openai"
        if probe_ollama(self.ollama_url):
            return "ollama"
        return "local"

    def effective_model(self) -> str:
        eff = self.effective_provider()
        if eff == "gemini":
            return self.gemini_model if self.gemini_model != "gemini-2.0-flash" else "gemini-flash-lite-latest"
        if eff == "openai":
            return self.openai_model
        if eff == "ollama":
            return self.ollama_model
        return "panelforge-ghibli-v2"


def config_dir() -> Path:
    override = os.environ.get("PANELFORGE_CONFIG_DIR")
    if override:
        p = Path(override)
    else:
        p = Path.home() / ".config" / "panelforge"
    p.mkdir(parents=True, exist_ok=True)
    return p


def config_path() -> Path:
    return config_dir() / "settings.json"


def load_settings() -> StudioSettings:
    p = config_path()
    if p.is_file():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            s = StudioSettings.model_validate(data)
            if s.gemini_model == "gemini-2.0-flash":
                s.gemini_model = "gemini-flash-lite-latest"
            return s
        except Exception:
            pass
    s = StudioSettings()
    save_settings(s)
    return s


def save_settings(settings: StudioSettings) -> StudioSettings:
    p = config_path()
    p.write_text(settings.model_dump_json(indent=2), encoding="utf-8")
    return settings


def probe_ollama(base_url: str = "http://127.0.0.1:11434", timeout: float = 0.6) -> bool:
    try:
        r = httpx.get(f"{base_url.rstrip('/')}/api/tags", timeout=timeout)
        return r.status_code == 200
    except Exception:
        return False

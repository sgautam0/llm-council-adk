"""Persistent runtime settings (models, MCP, feature flags)."""

from __future__ import annotations

import json
import os
import threading
from copy import deepcopy
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from .config import DATA_DIR, DEFAULT_SETTINGS

_lock = threading.Lock()

_settings_default = str(Path(DATA_DIR).parent / "settings.json")
SETTINGS_PATH = Path(os.getenv("SETTINGS_PATH", _settings_default))


class McpServerConfig(BaseModel):
    """One MCP server connection."""

    id: str
    name: str
    enabled: bool = True
    transport: str = "stdio"  # stdio | sse | http
    command: str = ""
    args: list[str] = Field(default_factory=list)
    url: str = ""
    env: dict[str, str] = Field(default_factory=dict)
    tool_filter: list[str] | None = None


class CouncilSettings(BaseModel):
    """User-editable council configuration."""

    council_models: list[str] = Field(default_factory=list)
    chairman_model: str = "gemini-2.5-pro"
    title_model: str = "gemini-2.5-flash"
    enable_google_search: bool = False
    mcp_servers: list[McpServerConfig] = Field(default_factory=list)


def _ensure_parent() -> None:
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)


def _merge_defaults(data: dict[str, Any]) -> dict[str, Any]:
    base = deepcopy(DEFAULT_SETTINGS)
    base.update({k: v for k, v in data.items() if v is not None})
    return base


def load_settings() -> CouncilSettings:
    """Load settings from disk or return defaults."""
    with _lock:
        if not SETTINGS_PATH.exists():
            return CouncilSettings(**DEFAULT_SETTINGS)
        try:
            raw = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            merged = _merge_defaults(raw)
            return CouncilSettings.model_validate(merged)
        except (json.JSONDecodeError, ValueError):
            return CouncilSettings(**DEFAULT_SETTINGS)


def save_settings(settings: CouncilSettings) -> CouncilSettings:
    """Persist settings to disk."""
    with _lock:
        _ensure_parent()
        data = settings.model_dump()
        SETTINGS_PATH.write_text(
            json.dumps(data, indent=2) + "\n",
            encoding="utf-8",
        )
        return settings


def reset_settings_to_defaults() -> CouncilSettings:
    """Delete persisted settings and return defaults."""
    with _lock:
        if SETTINGS_PATH.exists():
            SETTINGS_PATH.unlink()
        return CouncilSettings(**DEFAULT_SETTINGS)


def get_council_models() -> list[str]:
    return load_settings().council_models


def get_chairman_model() -> str:
    return load_settings().chairman_model


def get_title_model() -> str:
    return load_settings().title_model


def get_enable_google_search() -> bool:
    return load_settings().enable_google_search


def get_mcp_servers() -> list[McpServerConfig]:
    return [s for s in load_settings().mcp_servers if s.enabled]


def settings_for_api() -> dict[str, Any]:
    """Public settings payload for the UI (no secrets)."""
    s = load_settings()
    return {
        "council_models": s.council_models,
        "chairman_model": s.chairman_model,
        "title_model": s.title_model,
        "enable_google_search": s.enable_google_search,
        "mcp_servers": [m.model_dump() for m in s.mcp_servers],
        "has_openrouter_key": bool(os.getenv("OPENROUTER_API_KEY")),
        "has_gemini_key": bool(
            os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        ),
    }


# Suggested models for the settings UI
MODEL_PRESETS = [
    {"id": "gemini-2.5-pro", "label": "Gemini 2.5 Pro", "provider": "gemini"},
    {"id": "gemini-2.5-flash", "label": "Gemini 2.5 Flash", "provider": "gemini"},
    {"id": "gemini-2.0-flash", "label": "Gemini 2.0 Flash", "provider": "gemini"},
    {"id": "openai/gpt-4o", "label": "GPT-4o (OpenRouter)", "provider": "openrouter"},
    {"id": "anthropic/claude-sonnet-4", "label": "Claude Sonnet 4", "provider": "openrouter"},
    {"id": "deepseek/deepseek-chat", "label": "DeepSeek Chat (OpenRouter)", "provider": "openrouter"},
    {"id": "meta-llama/llama-3.1-8b-instruct", "label": "Llama 3.1 8B (OpenRouter)", "provider": "openrouter"},
    {"id": "qwen/qwen-2.5-7b-instruct", "label": "Qwen 2.5 7B (OpenRouter)", "provider": "openrouter"},
    {"id": "x-ai/grok-4", "label": "Grok 4", "provider": "openrouter"},
]

# One-click profiles for the Settings UI
SETTINGS_PROFILES = [
    {
        "id": "gemini-free",
        "label": "Gemini free tier",
        "description": "One council member; lowest API usage.",
        "council_models": ["gemini-2.5-flash"],
        "chairman_model": "gemini-2.5-flash",
        "title_model": "gemini-2.5-flash",
        "enable_google_search": False,
    },
    {
        "id": "gemini-research",
        "label": "Gemini + Search",
        "description": "Gemini council with Google Search on chairman.",
        "council_models": ["gemini-2.5-flash"],
        "chairman_model": "gemini-2.5-pro",
        "title_model": "gemini-2.5-flash",
        "enable_google_search": True,
    },
    {
        "id": "multi-openrouter",
        "label": "Multi-provider",
        "description": "OpenRouter council; Gemini chairman.",
        "council_models": [
            "openai/gpt-4o",
            "anthropic/claude-sonnet-4",
            "deepseek/deepseek-chat",
        ],
        "chairman_model": "gemini-2.5-pro",
        "title_model": "gemini-2.5-flash",
        "enable_google_search": False,
    },
]

MCP_PRESETS = [
    {
        "name": "Filesystem (stdio)",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", "/tmp"],
    },
    {
        "name": "Google Developer Knowledge (HTTP)",
        "transport": "http",
        "url": "https://developerknowledge.googleapis.com/mcp",
    },
]

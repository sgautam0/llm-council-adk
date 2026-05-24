"""Settings API routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .settings_store import (
    MCP_PRESETS,
    MODEL_PRESETS,
    SETTINGS_PROFILES,
    CouncilSettings,
    McpServerConfig,
    load_settings,
    reset_settings_to_defaults,
    save_settings,
    settings_for_api,
)
from .settings_validation import validate_settings

router = APIRouter(prefix="/api/settings", tags=["settings"])


class McpServerInput(BaseModel):
    id: str | None = None
    name: str
    enabled: bool = True
    transport: str = "stdio"
    command: str = ""
    args: list[str] = Field(default_factory=list)
    url: str = ""
    env: dict[str, str] = Field(default_factory=dict)
    tool_filter: list[str] | None = None


class UpdateSettingsRequest(BaseModel):
    council_models: list[str]
    chairman_model: str
    title_model: str
    enable_google_search: bool = False
    mcp_servers: list[McpServerInput] = Field(default_factory=list)


@router.get("")
async def get_settings():
    """Return current council settings and API key presence flags."""
    return {
        **settings_for_api(),
        "model_presets": MODEL_PRESETS,
        "mcp_presets": MCP_PRESETS,
        "settings_profiles": SETTINGS_PROFILES,
    }


@router.post("/reset")
async def reset_settings():
    """Restore default council settings."""
    reset_settings_to_defaults()
    return {
        **settings_for_api(),
        "model_presets": MODEL_PRESETS,
        "mcp_presets": MCP_PRESETS,
        "settings_profiles": SETTINGS_PROFILES,
    }


@router.put("")
async def update_settings(request: UpdateSettingsRequest):
    """Save council settings."""
    if not request.council_models:
        raise HTTPException(
            status_code=400,
            detail="At least one council model is required.",
        )
    if not request.chairman_model.strip():
        raise HTTPException(status_code=400, detail="Chairman model is required.")

    mcp_servers = []
    for raw in request.mcp_servers:
        data = raw.model_dump()
        if not data.get("id"):
            data["id"] = str(uuid.uuid4())
        mcp_servers.append(McpServerConfig.model_validate(data))

    settings = CouncilSettings(
        council_models=[m.strip() for m in request.council_models if m.strip()],
        chairman_model=request.chairman_model.strip(),
        title_model=request.title_model.strip(),
        enable_google_search=request.enable_google_search,
        mcp_servers=mcp_servers,
    )
    errors = validate_settings(settings)
    if errors:
        raise HTTPException(
            status_code=400,
            detail={"message": "Invalid settings", "errors": errors},
        )
    save_settings(settings)
    return settings_for_api()

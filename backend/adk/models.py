"""Resolve model identifiers to ADK-compatible model objects."""

from __future__ import annotations

import os
import re
from typing import Any

from google.adk.models.lite_llm import LiteLlm

from ..config import OPENROUTER_API_KEY, OPENROUTER_API_BASE


def _is_gemini_model(model_id: str) -> bool:
    return model_id.startswith("gemini-") or model_id.startswith("google/")


def model_slug(model_id: str) -> str:
    """Python-safe slug from a model identifier."""
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", model_id).strip("_").lower()
    if not slug or not slug[0].isalpha():
        slug = f"m_{slug}"
    return slug[:48]


def resolve_adk_model(model_id: str) -> Any:
    """
    Return an ADK model spec for LlmAgent.

    - gemini-* → string model name (native google-genai)
    - other IDs → LiteLlm via OpenRouter
    """
    if _is_gemini_model(model_id):
        if model_id.startswith("google/"):
            return model_id.split("/", 1)[1]
        return model_id

    if not OPENROUTER_API_KEY:
        raise ValueError(
            f"OPENROUTER_API_KEY is required for council model '{model_id}'. "
            "Set it in .env or use a gemini-* chairman/council model."
        )

    litellm_id = model_id if model_id.startswith("openrouter/") else f"openrouter/{model_id}"
    return LiteLlm(
        model=litellm_id,
        api_key=OPENROUTER_API_KEY,
        api_base=OPENROUTER_API_BASE,
    )

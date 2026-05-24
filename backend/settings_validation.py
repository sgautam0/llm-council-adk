"""Validate council settings before save."""

from __future__ import annotations

import os
import re

from .settings_store import CouncilSettings

_GEMINI_PREFIXES = ("gemini-", "google/")


def is_gemini_model(model_id: str) -> bool:
    return model_id.startswith(_GEMINI_PREFIXES)


def model_provider(model_id: str) -> str:
    return "gemini" if is_gemini_model(model_id) else "openrouter"


def _has_gemini_key() -> bool:
    return bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))


def _has_openrouter_key() -> bool:
    return bool(os.getenv("OPENROUTER_API_KEY"))


def validate_model_id(model_id: str) -> str | None:
    """Return an error message if model_id is invalid, else None."""
    trimmed = model_id.strip()
    if not trimmed:
        return "Model ID cannot be empty."
    if len(trimmed) > 120:
        return f"Model ID too long: {trimmed[:40]}…"
    if re.search(r"\s", trimmed):
        return f"Model ID cannot contain whitespace: {trimmed!r}"
    if ":free" in trimmed.lower():
        return (
            f"Model ID {trimmed!r} looks like a deprecated OpenRouter free-tier ID. "
            "Use gemini-* for free tier, or a current OpenRouter model ID."
        )
    if is_gemini_model(trimmed):
        if not _has_gemini_key():
            return (
                f"GEMINI_API_KEY is required for model {trimmed!r}. "
                "Add it to .env or pick an OpenRouter model."
            )
        return None
    if not _has_openrouter_key():
        return (
            f"OPENROUTER_API_KEY is required for model {trimmed!r}. "
            "Add it to .env or use a gemini-* model."
        )
    return None


def validate_settings(settings: CouncilSettings) -> list[str]:
    """Return a list of validation errors (empty if valid)."""
    errors: list[str] = []

    if not settings.council_models:
        errors.append("At least one council model is required.")

    seen: set[str] = set()
    for model_id in settings.council_models:
        if model_id in seen:
            errors.append(f"Duplicate council model: {model_id}")
        seen.add(model_id)
        err = validate_model_id(model_id)
        if err:
            errors.append(err)

    for label, model_id in (
        ("Chairman", settings.chairman_model),
        ("Title", settings.title_model),
    ):
        err = validate_model_id(model_id)
        if err:
            errors.append(f"{label} model: {err}")

    if settings.enable_google_search and not is_gemini_model(settings.chairman_model):
        errors.append(
            "Google Search requires a Gemini chairman model (gemini-* or google/*)."
        )

    return errors

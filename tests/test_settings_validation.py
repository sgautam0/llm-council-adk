"""Tests for settings validation."""

import pytest

from backend.settings_store import CouncilSettings
from backend.settings_validation import validate_model_id, validate_settings


@pytest.fixture(autouse=True)
def clear_keys(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)


def test_validate_gemini_requires_key(monkeypatch):
    err = validate_model_id("gemini-2.5-flash")
    assert err and "GEMINI_API_KEY" in err

    monkeypatch.setenv("GEMINI_API_KEY", "x")
    assert validate_model_id("gemini-2.5-flash") is None


def test_validate_openrouter_requires_key(monkeypatch):
    err = validate_model_id("openai/gpt-4o")
    assert err and "OPENROUTER_API_KEY" in err

    monkeypatch.setenv("OPENROUTER_API_KEY", "x")
    assert validate_model_id("openai/gpt-4o") is None


def test_reject_deprecated_free_tier_ids(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "x")
    err = validate_model_id("deepseek/deepseek-chat:free")
    assert err and "deprecated" in err.lower()


def test_google_search_requires_gemini_chairman(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setenv("OPENROUTER_API_KEY", "x")
    settings = CouncilSettings(
        council_models=["gemini-2.5-flash"],
        chairman_model="openai/gpt-4o",
        title_model="gemini-2.5-flash",
        enable_google_search=True,
    )
    errors = validate_settings(settings)
    assert any("Google Search" in e for e in errors)

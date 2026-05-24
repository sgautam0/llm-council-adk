"""Tests for ADK model resolution."""

import pytest

from backend.adk import models as models_module
from backend.adk.models import _is_gemini_model, model_slug, resolve_adk_model


def test_is_gemini_model():
    assert _is_gemini_model("gemini-2.5-flash") is True
    assert _is_gemini_model("google/gemini-2.5-pro") is True
    assert _is_gemini_model("openai/gpt-4o") is False


def test_model_slug():
    assert model_slug("openai/gpt-4o") == "openai_gpt_4o"
    assert model_slug("123-bad") == "m_123_bad"


def test_resolve_gemini_native():
    assert resolve_adk_model("gemini-2.5-flash") == "gemini-2.5-flash"
    assert resolve_adk_model("google/gemini-2.5-pro") == "gemini-2.5-pro"


def test_resolve_openrouter_requires_key(monkeypatch):
    monkeypatch.setattr(models_module, "OPENROUTER_API_KEY", None)
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        resolve_adk_model("openai/gpt-4o")


def test_resolve_openrouter_litellm(monkeypatch):
    monkeypatch.setattr(models_module, "OPENROUTER_API_KEY", "test-key")
    model = resolve_adk_model("openai/gpt-4o")
    assert model.model == "openrouter/openai/gpt-4o"

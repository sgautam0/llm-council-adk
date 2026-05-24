"""Configuration for the LLM Council."""

import os
from dotenv import load_dotenv

load_dotenv()

# --- API keys (env only — never stored in settings.json) ---
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_API_BASE = os.getenv("OPENROUTER_API_BASE", "https://openrouter.ai/api/v1")

# Prefer GEMINI_API_KEY; google-genai uses GOOGLE_API_KEY when both are set.
_gemini = os.getenv("GEMINI_API_KEY")
_google = os.getenv("GOOGLE_API_KEY")
GEMINI_API_KEY = _gemini or _google
if _gemini:
    os.environ["GOOGLE_API_KEY"] = _gemini
elif _google and not _gemini:
    os.environ.setdefault("GOOGLE_API_KEY", _google)

# Data directory
DATA_DIR = os.getenv("DATA_DIR", "data/conversations")

# CORS (comma-separated origins; empty = dev defaults in main.py)
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "")

# Default runtime settings (overridden by data/settings.json via settings_store)
# Use gemini-* IDs when only GEMINI_API_KEY is set (no OpenRouter credits needed).
# One model = fewer API calls (important on Gemini free tier).
DEFAULT_COUNCIL_MODELS = [
    "gemini-2.5-flash",
]

DEFAULT_SETTINGS = {
    "council_models": DEFAULT_COUNCIL_MODELS,
    "chairman_model": os.getenv("CHAIRMAN_MODEL", "gemini-2.5-flash"),
    "title_model": os.getenv("TITLE_MODEL", "gemini-2.5-flash"),
    "enable_google_search": os.getenv("ENABLE_GOOGLE_SEARCH", "false").lower()
    in ("1", "true", "yes"),
    "mcp_servers": [],
}

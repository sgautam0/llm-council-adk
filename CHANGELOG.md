# Changelog

All notable changes to **llm-council-adk** are documented here.

## [0.2.0] - 2025-05-24

### Added

- Google ADK backend (`backend/adk/`) replacing direct OpenRouter HTTP for council flows
- Gemini-native models (`gemini-*`) — run with only `GEMINI_API_KEY`
- OpenRouter council via ADK LiteLLM adapter
- Docker Compose stack (API + nginx frontend)
- Settings UI: models, chairman, Google Search, MCP servers
- Settings profiles: Gemini free tier, Gemini + Search, Multi-provider
- Settings reset endpoint and UI button
- Model validation on save (rejects deprecated `:free` IDs, missing keys)
- `/api/diagnostics` health check
- ADK agent tree for `adk web llm_council_agent`
- Pytest suite for ranking, models, and settings validation
- GitHub Actions CI
- Open-source docs: LICENSE, CONTRIBUTING, SECURITY, docs/

### Changed

- Project renamed to **llm-council-adk**
- Default council: single `gemini-2.5-flash` member
- README rewritten for Gemini-first quickstart
- Removed legacy OpenRouter HTTP client, non-stream message API, and duplicate council code paths

### Removed (cleanup)

- `backend/openrouter.py`, `backend/council.py`, root `main.py`
- `POST /api/conversations/{id}/message` (non-stream) — use `/message/stream` only
- `run_full_council()` — superseded by `run_full_council_streaming()`

### Attribution

- Inspired by [Andrej Karpathy's LLM Council](https://github.com/karpathy/llm-council)

## [0.1.0] - upstream baseline

- Original Karpathy LLM Council: OpenRouter-only, 3-stage deliberation, React UI

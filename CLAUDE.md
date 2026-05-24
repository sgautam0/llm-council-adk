# CLAUDE.md - Technical Notes for LLM Council ADK

Technical details and implementation notes for AI-assisted development sessions.

## Project Overview

**llm-council-adk** is a maintained fork inspired by [karpathy/llm-council](https://github.com/karpathy/llm-council). Multiple LLMs answer a question, anonymously peer-review each other, and a chairman synthesizes the final answer.

All LLM calls go through **Google ADK** (`LlmAgent` + `InMemoryRunner`), not direct HTTP to providers.

## Architecture

### Backend (`backend/`)

**`config.py`**
- Env vars: `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `DATA_DIR`, `CORS_ORIGINS`
- `DEFAULT_SETTINGS` — used when `data/settings.json` is missing
- Council/chairman models are **not** hardcoded here anymore; use Settings UI or `data/settings.json`

**`adk/council_service.py`** — Production orchestration (FastAPI path)
- Stage 1/2/3 via `invoke_llm()` + `asyncio.gather`
- SSE events via `run_full_council_streaming()`

**`adk/llm_invoke.py`**
- Single-turn ADK `LlmAgent` wrapper; returns `InvokeResult(text, error)`

**`adk/models.py`**
- `gemini-*` → native google-genai string
- Other IDs → `LiteLlm` via OpenRouter

**`adk/agent_factory.py`**
- Agent tree for `adk web llm_council_agent` (debugging)
- FastAPI does **not** use this tree — it calls `council_service` directly for SSE

**`ranking.py`**
- Deterministic parse/aggregate — no LLM calls

**`settings_store.py`** + **`settings_routes.py`**
- Persistent config in `data/settings.json`
- Profiles, reset endpoint, validation on save

**`storage.py`**
- JSON conversations in `data/conversations/`

**`main.py`**
- FastAPI on port **8001**
- Council messages: `POST /api/conversations/{id}/message/stream` (SSE)

### Frontend (`frontend/src/`)

- **`App.jsx`** — uses `sendMessageStream` only
- **`Settings.jsx`** — models, profiles, reset, Google Search, MCP
- Stage tabs unchanged: Stage1, Stage2, Stage3

## Key Design Decisions

### Stage 2 anonymization
Models see Response A/B/C; `label_to_model` mapping returned in metadata; frontend de-anonymizes for display.

### Two ADK execution paths
| Path | Entry | Why |
|------|-------|-----|
| Production | `council_service.py` | Fine-grained SSE stage events |
| Debug | `llm_council_agent/agent.py` → `build_council_root_agent()` | `adk web` visual agent tree |

### Error handling
Graceful degradation: partial council failures continue; Stage 1 total failure returns helpful error with per-model details.

## Running

```bash
# Backend (from repo root)
uv run python -m backend.main

# Frontend
cd frontend && npm run dev

# Docker
docker compose up --build

# ADK dev UI
uv run adk web llm_council_agent

# Tests
uv run pytest
```

## Common Gotchas

1. **Import path:** Run backend as `python -m backend.main` from repo root
2. **Docker Compose v1:** Use `docker-compose` (no top-level `name:` in compose file) or `docker compose` v2
3. **Persisted bad settings:** Settings UI → Reset defaults, or `POST /api/settings/reset`
4. **Gemini free tier:** One council member (`gemini-2.5-flash`); many API calls per user message
5. **Metadata:** `label_to_model` and `aggregate_rankings` stored in message JSON when saved; also in SSE `stage2_complete` metadata

## Removed (ADK migration)

- ~~`backend/openrouter.py`~~ — replaced by ADK LiteLLM in `adk/models.py`
- ~~`backend/council.py`~~ — shim removed; import from `adk.council_service` directly
- ~~root `main.py`~~ — unused placeholder

## Docs

- [README.md](README.md) — user quickstart
- [DESIGN.md](DESIGN.md) — architecture
- [docs/providers.md](docs/providers.md) — Gemini vs OpenRouter
- [docs/docker.md](docs/docker.md) — Docker troubleshooting

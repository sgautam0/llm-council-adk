# Contributing to LLM Council ADK

Thank you for helping improve this project! This is a community-maintained fork inspired by [karpathy/llm-council](https://github.com/karpathy/llm-council).

## Getting started

1. Fork and clone the repo
2. Copy `.env.example` to `.env` and add at least `GEMINI_API_KEY`
3. Install dependencies:

```bash
uv sync
uv sync --extra dev
cd frontend && npm install
```

4. Run locally:

```bash
uv run python -m backend.main    # terminal 1
cd frontend && npm run dev       # terminal 2
```

Or use Docker: `docker compose up --build`

## Running tests

```bash
uv run pytest
```

Tests should not require live API keys. Ranking and validation tests are fully offline.

## Project layout

| Path | Purpose |
|------|---------|
| `backend/adk/` | Google ADK integration, council orchestration |
| `backend/ranking.py` | Deterministic ranking parse/aggregate |
| `backend/settings_store.py` | Persistent settings |
| `frontend/src/` | React UI |
| `llm_council_agent/` | ADK CLI entry (`adk web`) |
| `tests/` | Pytest suite |

See [DESIGN.md](DESIGN.md) for architecture.

## Pull requests

1. Open an issue for large changes (optional but appreciated)
2. Keep PRs focused — one feature or fix per PR
3. Run `uv run pytest` before submitting
4. Update README or docs if behavior changes
5. Do not commit `.env`, API keys, or `data/` contents

## Reporting bugs

Include:

- How you run the app (Docker vs local)
- Council/chairman models from Settings
- Whether `GEMINI_API_KEY` / `OPENROUTER_API_KEY` are set (not the values)
- Error message or `/api/diagnostics` output
- Steps to reproduce

## Code style

- Match existing patterns in the file you're editing
- Python: relative imports in `backend/` (`from .config import ...`)
- Frontend: functional React components, existing CSS conventions
- Avoid drive-by refactors unrelated to your change

## Questions

Open a GitHub Discussion or Issue. Be respectful and constructive.

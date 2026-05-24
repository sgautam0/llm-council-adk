# LLM Council ADK — Architecture

This fork evolves the original [Karpathy LLM Council](https://github.com/karpathy/llm-council) into an **agent-based** system built on [Google ADK](https://google.github.io/adk-docs/) (Agent Development Kit), while keeping the existing React UI and 3-stage deliberation model.

**Project name:** llm-council-adk

## Fork vs upstream

**Treat this repo as your own product.** You do not need to maintain compatibility with upstream unless you want to cherry-pick fixes.

| Approach | When to use |
|----------|-------------|
| **New project (recommended)** | Rename, relicense if needed, own roadmap (ADK, Docker, MCP). Ignore upstream except inspiration. |
| **Active fork** | Keep `upstream` remote, occasionally merge bugfixes from original; expect conflicts on `backend/`. |

Upstream is explicitly unsupported (“vibe code, no maintenance”). Your ADK rewrite is a different architecture — merging back is unlikely.

## System context

```mermaid
flowchart TB
  subgraph client [React UI]
    UI[ChatInterface + Stage tabs]
  end

  subgraph api [FastAPI :8001]
    REST[Conversations CRUD]
    SSE[SSE /message/stream]
    ADAPT[Council ADK adapter]
  end

  subgraph agents [Google ADK]
    S1[Stage 1: parallel LlmAgents]
    PREP[Prepare ranking state]
    S2[Stage 2: parallel evaluators]
    AGG[Aggregate rankings]
    CH[Chairman LlmAgent + tools]
  end

  subgraph external [Providers]
    OR[OpenRouter via LiteLLM]
    GM[Gemini API]
    MCP[MCP servers optional]
  end

  UI --> REST
  UI --> SSE
  SSE --> ADAPT
  ADAPT --> S1 --> PREP --> S2 --> AGG --> CH
  S1 --> OR
  S2 --> OR
  CH --> GM
  CH --> MCP
```

## Layers

| Layer | Location | Responsibility |
|-------|----------|----------------|
| **UI** | `frontend/` | ChatGPT-style shell; stage transparency unchanged |
| **API** | `backend/main.py` | HTTP, CORS, JSON storage, SSE |
| **Council service** | `backend/adk/council_service.py` | Stage orchestration, parallel ADK LLM calls |
| **ADK agents** | `backend/adk/agent_factory.py`, `llm_council_agent/` | Agent definitions + `root_agent` for `adk web` |
| **Ranking logic** | `backend/ranking.py` | Deterministic parse/aggregate (no LLM) |
| **Config** | `backend/config.py` | Models, API keys, feature flags |

## Council workflow (unchanged semantics)

1. **Stage 1 — Opinions:** Each council model answers the user query in parallel (`asyncio.gather` + ADK `LlmAgent` per model).
2. **Prepare:** Anonymize as Response A/B/C…; build ranking prompt; store `label_to_model`.
3. **Stage 2 — Peer review:** Same models rank anonymized responses in parallel.
4. **Aggregate:** Parse `FINAL RANKING:` blocks; compute average rank per model.
5. **Stage 3 — Chairman:** One `LlmAgent` synthesizes final answer (Gemini recommended; optional Google Search / MCP tools).

## ADK integration choices

- **LLM calls:** Each model is an ADK `LlmAgent` invoked via `InMemoryRunner` (see `backend/adk/llm_invoke.py`).
- **OpenRouter council:** `LiteLlm(model="openrouter/<id>")` per member.
- **Chairman:** Native Gemini (`gemini-2.5-pro` or config) for best tool support; can use OpenRouter via LiteLLM if configured.
- **Full agent tree:** `llm_council_agent/agent.py` exports `root_agent` (`SequentialAgent` + `ParallelAgent` + custom steps) for `adk web` debugging.
- **FastAPI path:** `council_service.py` runs the same stages explicitly so SSE can emit `stage1_complete`, etc., without parsing ADK event streams.

## Configuration (environment)

```bash
# Required for OpenRouter council members
OPENROUTER_API_KEY=sk-or-v1-...

# Required for Gemini chairman / title (GOOGLE_API_KEY also accepted by google-genai)
GEMINI_API_KEY=...

# Optional
CHAIRMAN_MODEL=gemini-2.5-pro
TITLE_MODEL=gemini-2.5-flash
ENABLE_GOOGLE_SEARCH=false
DATA_DIR=data/conversations
```

Council model list is configured in **Settings UI** → `data/settings.json` (defaults in `backend/config.py` → `DEFAULT_SETTINGS`).

## API contract (unchanged for frontend)

- `POST /api/conversations/{id}/message/stream` — SSE events: `stage1_start`, `stage1_complete`, `stage2_*`, `stage3_*`, `complete`, `error`
- Response shapes: `stage1[]`, `stage2[]`, `stage3{}`, `metadata{label_to_model, aggregate_rankings}`

## Implemented (Docker, MCP, Settings)

| Feature | Location |
|---------|----------|
| Docker | `Dockerfile`, `docker-compose.yml`, `docker/nginx.conf` |
| Settings API | `GET/PUT /api/settings` → `data/settings.json` |
| Settings UI | `frontend/src/components/Settings.jsx` |
| MCP | `backend/adk/mcp_tools.py` → chairman `McpToolset` |

## Future phases

| Phase | Work |
|-------|------|
| Agent Engine | Deploy `root_agent` to Vertex Agent Engine |
| Token streaming | Character-level Stage 3 in UI |

## Running

```bash
# API + React (existing)
./start.sh

# ADK dev UI (agent tree only)
cd llm_council_agent && uv run adk web
```

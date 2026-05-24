# LLM Council ADK

![llmcouncil](header.jpg)

**Multi-LLM deliberation with anonymous peer review** — rebuilt on [Google ADK](https://google.github.io/adk-docs/) (Agent Development Kit).

Instead of asking one LLM, you assemble a **council**: multiple models answer independently, anonymously rank each other's work, and a **chairman** synthesizes a final answer. This repo is an actively maintained fork inspired by [Andrej Karpathy's LLM Council](https://github.com/karpathy/llm-council) (no longer maintained upstream).

## What's new in this fork

| Feature | Description |
|---------|-------------|
| **Google ADK** | All LLM calls via ADK `LlmAgent` + `InMemoryRunner` |
| **Gemini-native** | Run with only `GEMINI_API_KEY` — no OpenRouter required |
| **OpenRouter** | Optional multi-provider council via LiteLLM |
| **Docker** | One-command deploy: UI + API + persistent settings |
| **Settings UI** | Models, chairman, Google Search, MCP — no code edits |
| **Chairman tools** | Google Search + MCP servers on Stage 3 |

## How it works

1. **Stage 1 — Opinions:** Each council model answers in parallel.
2. **Stage 2 — Peer review:** Models rank anonymized responses (Response A, B, C…).
3. **Stage 3 — Chairman:** One model synthesizes the final answer.

See [DESIGN.md](DESIGN.md) for architecture details.

---

## Quick start (Gemini only — recommended)

### 1. Get a Gemini API key

Create a key at [Google AI Studio](https://aistudio.google.com/apikey).

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env — set GEMINI_API_KEY only
```

### 3. Run with Docker

```bash
docker compose up --build
```

Open **http://localhost:8080**

In **Settings** (gear icon), apply **Gemini free tier** profile and **Save**.

> Each user message triggers several LLM calls (Stage 1 + Stage 2 per member + chairman). On Gemini free tier, use **one** council member (`gemini-2.5-flash`).

---

## Local development (without Docker)

**Requirements:** [uv](https://docs.astral.sh/uv/), Node.js 22+

```bash
# Backend
uv sync
uv sync --extra dev   # optional: pytest

# Frontend
cd frontend && npm install && cd ..

# Configure
cp .env.example .env
# Add GEMINI_API_KEY

# Run (two terminals)
uv run python -m backend.main          # http://localhost:8001
cd frontend && npm run dev             # http://localhost:5173
```

Or use `./start.sh` to run both.

---

## API keys

| Variable | Required when |
|----------|----------------|
| `GEMINI_API_KEY` | Council, chairman, or title uses `gemini-*` / `google/*` |
| `OPENROUTER_API_KEY` | Council uses OpenRouter models (`openai/...`, `anthropic/...`, etc.) |

Copy [.env.example](.env.example) to `.env`. Keys are **never** stored in Settings — only in environment variables.

**Diagnostics:** `GET http://localhost:8001/api/diagnostics` — checks keys and runs a test Gemini call.

---

## Settings UI

Click the **gear icon** in the sidebar:

- **Quick profiles** — Gemini free tier, Gemini + Search, Multi-provider
- **Council members** — models for Stages 1–2
- **Chairman & title** — Stage 3 synthesis + conversation titles
- **Google Search** — chairman tool (Gemini only)
- **MCP servers** — chairman tools (HTTP/SSE best in Docker)
- **Reset defaults** — clears bad persisted settings (fixes common Docker volume issues)

---

## Docker reference

| Service | URL |
|---------|-----|
| UI (nginx) | http://localhost:8080 |
| API | http://localhost:8001 |

Data persists in Docker volume `council-data` (`settings.json` + conversations).

```bash
# Reset persisted settings (if council models break)
docker compose down
docker volume rm llm-council-adk_council-data   # or llm-council_council-data
docker compose up -d
```

See [docs/docker.md](docs/docker.md) for troubleshooting.

---

## ADK dev UI

Inspect the agent tree with Google's ADK web UI:

```bash
uv run adk web llm_council_agent
```

---

## Tech stack

- **Backend:** FastAPI, Google ADK, LiteLLM (OpenRouter), MCP
- **Frontend:** React + Vite, react-markdown
- **Storage:** JSON files in `data/`
- **Package management:** uv (Python), npm (frontend)

---

## Testing

```bash
uv sync --extra dev
uv run pytest
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Bug reports and PRs welcome.

---

## License

MIT — see [LICENSE](LICENSE). Inspired by Andrej Karpathy's original LLM Council.

---

## Roadmap

- [ ] Token streaming in Stage 3 UI
- [ ] Vertex Agent Engine deployment
- [ ] Conversation export (Markdown)
- [ ] Chairman tool-use transparency in UI
- [ ] Direct provider keys (Anthropic, OpenAI, etc.) — future; use OpenRouter for multi-model today

Track progress in [CHANGELOG.md](CHANGELOG.md) and GitHub Issues.

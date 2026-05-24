# Docker guide

## Quick start

```bash
cp .env.example .env
# Add GEMINI_API_KEY (minimum)

docker compose up --build
```

> **Note:** Use `docker compose` (Compose v2, plugin). If you only have legacy `docker-compose` v1, the same command is `docker-compose up --build -d`. Optional project name: `COMPOSE_PROJECT_NAME=llm-council-adk docker compose up -d`.

- UI: http://localhost:8080
- API: http://localhost:8001
- Diagnostics: http://localhost:8001/api/diagnostics

## Services

| Service | Image | Port | Role |
|---------|-------|------|------|
| `web` | nginx + Vite build | 8080 | React UI, proxies `/api/` to API |
| `api` | Python 3.11 + ADK | 8001 | FastAPI backend |

## Persistent data

Settings and conversations live in Docker volume `council-data`:

```
/app/data/settings.json
/app/data/conversations/*.json
```

Settings survive container restarts. This is usually what you want, but **bad settings persist too** (e.g. invalid OpenRouter model IDs).

### Reset settings

**Option A — Settings UI**

1. Open http://localhost:8080
2. Gear icon → **Reset defaults** → **Save settings**

**Option B — API**

```bash
curl -X POST http://localhost:8080/api/settings/reset
```

**Option C — Delete volume**

```bash
docker compose down
docker volume ls | grep council
docker volume rm llm-council_council-data   # name may vary
docker compose up -d
```

After volume reset, defaults apply: one `gemini-2.5-flash` council member.

## Environment variables

Set in `.env` (loaded by `docker-compose.yml`):

| Variable | Purpose |
|----------|---------|
| `GEMINI_API_KEY` | Gemini models |
| `OPENROUTER_API_KEY` | OpenRouter council models |
| `CHAIRMAN_MODEL` | Optional default before first Settings save |
| `DATA_DIR` | Overridden in compose to `/app/data/conversations` |

## MCP in Docker

- **HTTP/SSE MCP** — works well (URL reachable from container)
- **stdio MCP** — requires command in container (e.g. `npx` is installed in API image)

## Logs

```bash
docker compose logs -f api
docker compose logs -f web
```

## Rebuild after code changes

```bash
docker compose up --build -d
```

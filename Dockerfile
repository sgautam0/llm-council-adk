FROM python:3.11-slim

WORKDIR /app

# Node.js for stdio MCP servers (npx)
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates \
    && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY pyproject.toml uv.lock ./
COPY backend ./backend
COPY llm_council_agent ./llm_council_agent

RUN uv sync --frozen --no-dev

ENV DATA_DIR=/app/data/conversations
ENV SETTINGS_PATH=/app/data/settings.json
ENV PYTHONUNBUFFERED=1

EXPOSE 8001

CMD ["uv", "run", "python", "-m", "backend.main"]

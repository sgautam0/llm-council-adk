# Security Policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 0.2.x   | Yes       |
| < 0.2   | No        |

## Reporting a vulnerability

**Do not open a public GitHub issue for security vulnerabilities.**

Please report security issues privately by opening a GitHub Security Advisory on this repository, or contact the maintainers directly if that option is unavailable.

Include:

- Description of the vulnerability
- Steps to reproduce
- Impact assessment
- Suggested fix (if any)

We aim to acknowledge reports within 7 days.

## API keys and secrets

- **Never** commit `.env` files or API keys to the repository
- **Never** paste API keys in GitHub Issues, PRs, or discussions
- If a key is exposed, **rotate it immediately** at the provider:
  - [Google AI Studio](https://aistudio.google.com/apikey)
  - [OpenRouter](https://openrouter.ai/)

Settings UI stores **model names and MCP config only** — not API keys. Keys are read from environment variables at runtime.

## Docker

- `.env` is loaded via `env_file` in docker-compose — keep it out of version control
- The Docker image does not bake in secrets (`.env` is in `.dockerignore`)

## MCP servers

MCP servers configured in Settings can execute tools with the privileges of the API container. Only enable MCP servers you trust. Stdio MCP runs `npx` inside the container.

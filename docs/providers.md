# Provider setup

LLM Council ADK supports two model providers. You can use one or both.

## Gemini only (recommended for getting started)

**Best for:** Free tier, single-provider setup, Google Search on chairman.

1. Get a key: [Google AI Studio](https://aistudio.google.com/apikey)
2. Add to `.env`:

```bash
GEMINI_API_KEY=your-key-here
```

3. In Settings, apply **Gemini free tier** profile:
   - Council: `gemini-2.5-flash` (one member)
   - Chairman: `gemini-2.5-flash`
   - Google Search: off (unless you need web access)

### Gemini free tier tips

- Use **one** council member — each message uses many API calls
- Typical flow: 1× Stage 1 + 1× Stage 2 + 1× chairman ≈ 3+ calls minimum
- On 429 quota errors: wait a minute, reduce council size, or enable billing

### Do not set conflicting keys

If both `GEMINI_API_KEY` and `GOOGLE_API_KEY` are in `.env`, the Google SDK may prefer `GOOGLE_API_KEY`. Use only `GEMINI_API_KEY` unless you know they are identical.

---

## OpenRouter (multi-provider council)

**Best for:** Comparing GPT, Claude, DeepSeek, etc. side by side.

1. Get a key: [openrouter.ai](https://openrouter.ai/)
2. Add to `.env`:

```bash
OPENROUTER_API_KEY=sk-or-v1-...
GEMINI_API_KEY=...   # still recommended for chairman
```

3. In Settings, apply **Multi-provider** profile or add OpenRouter model IDs manually.

### Model ID format

| Provider | Example ID |
|----------|------------|
| OpenAI | `openai/gpt-4o` |
| Anthropic | `anthropic/claude-sonnet-4` |
| DeepSeek | `deepseek/deepseek-chat` |
| Gemini via OpenRouter | `google/gemini-2.5-pro` |

Use `gemini-*` IDs directly (without OpenRouter) when you have `GEMINI_API_KEY` — it's simpler and supports chairman tools.

### Deprecated IDs

Avoid old OpenRouter free-tier IDs like `deepseek/deepseek-chat:free` — they often return 404. The Settings UI rejects `:free` suffixes on save.

---

## Chairman and title models

| Role | Default | Notes |
|------|---------|-------|
| Chairman | `gemini-2.5-flash` | Stage 3 synthesis; tools attach here |
| Title | `gemini-2.5-flash` | Short conversation titles |

**Google Search** and **MCP** require a Gemini chairman (`gemini-*` or `google/*`).

---

## Verify setup

```bash
curl -s http://localhost:8001/api/diagnostics | python3 -m json.tool
```

Look for `"test_ok": true`.

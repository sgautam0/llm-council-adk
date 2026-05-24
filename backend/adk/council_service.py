"""3-stage LLM Council orchestration via Google ADK."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable, Awaitable, Optional

from .. import settings_store
from .mcp_tools import build_mcp_toolsets
from ..ranking import (
    build_chairman_prompt,
    build_label_to_model,
    build_ranking_prompt,
    calculate_aggregate_rankings,
    parse_ranking_from_text,
)
from .llm_invoke import invoke_llm
from .models import model_slug, resolve_adk_model

logger = logging.getLogger(__name__)

def _stage1_failure_message(errors: list[dict[str, str]] | None = None) -> str:
    lines = [
        "All council models failed in Stage 1.",
        "Common fixes:",
        "• Settings (gear): use only gemini-2.5-flash and ONE council member on free tier.",
        "• .env: set GEMINI_API_KEY (remove stale GOOGLE_API_KEY if it overrides).",
        "• Gemini quota: wait 1 minute or enable billing at https://aistudio.google.com/",
    ]
    if errors:
        lines.append("Errors:")
        for e in errors[:5]:
            lines.append(f"  • {e.get('model', '?')}: {e.get('error', 'unknown')}")
    return "\n".join(lines)


_STAGE1_INSTRUCTION = (
    "You are a member of an LLM council. Answer the user's question clearly, "
    "accurately, and with appropriate depth. Do not mention other models."
)
_STAGE2_INSTRUCTION = (
    "You are a peer reviewer in an LLM council. Follow the user's message exactly. "
    "Provide individual evaluations, then end with a FINAL RANKING section in the "
    "required format."
)


def _chairman_tools() -> list:
    tools: list = []
    if settings_store.get_enable_google_search():
        try:
            from google.adk.tools.google_search_tool import GoogleSearchTool

            tools.append(GoogleSearchTool())
        except ImportError:
            logger.warning("GoogleSearchTool unavailable; skipping web search.")
    tools.extend(build_mcp_toolsets())
    return tools


async def _query_council_model(
    model_id: str, user_message: str, instruction: str
) -> tuple[Optional[str], Optional[str]]:
    result = await invoke_llm(
        name=f"council_{model_slug(model_id)}",
        model=resolve_adk_model(model_id),
        instruction=instruction,
        user_message=user_message,
    )
    return result.text, result.error


async def stage1_collect_responses(
    user_query: str,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Stage 1: parallel first opinions. Returns (successes, errors)."""

    async def one(model_id: str) -> tuple[Optional[dict[str, Any]], Optional[dict[str, str]]]:
        text, err = await _query_council_model(model_id, user_query, _STAGE1_INSTRUCTION)
        if text:
            return {"model": model_id, "response": text}, None
        return None, {"model": model_id, "error": err or "unknown error"}

    models = settings_store.get_council_models()
    pairs = await asyncio.gather(*[one(m) for m in models])
    results = [p[0] for p in pairs if p[0] is not None]
    errors = [p[1] for p in pairs if p[1] is not None]
    return results, errors


async def stage2_collect_rankings(
    user_query: str,
    stage1_results: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Stage 2: anonymized peer rankings in parallel."""
    ranking_prompt = build_ranking_prompt(user_query, stage1_results)
    label_to_model = build_label_to_model(stage1_results)

    async def one(model_id: str) -> Optional[dict[str, Any]]:
        text, _err = await _query_council_model(model_id, ranking_prompt, _STAGE2_INSTRUCTION)
        if text:
            return {
                "model": model_id,
                "ranking": text,
                "parsed_ranking": parse_ranking_from_text(text),
            }
        return None

    models = settings_store.get_council_models()
    results = await asyncio.gather(*[one(m) for m in models])
    return [r for r in results if r is not None], label_to_model


async def stage3_synthesize_final(
    user_query: str,
    stage1_results: list[dict[str, Any]],
    stage2_results: list[dict[str, Any]],
) -> dict[str, Any]:
    """Stage 3: chairman synthesis."""
    prompt = build_chairman_prompt(user_query, stage1_results, stage2_results)
    result = await invoke_llm(
        name="chairman",
        model=resolve_adk_model(settings_store.get_chairman_model()),
        instruction=(
            "You are the Chairman of an LLM Council. Synthesize the council's work "
            "into one clear, accurate final answer."
        ),
        user_message=prompt,
        tools=_chairman_tools(),
    )
    text = result.text
    if text is None:
        return {
            "model": settings_store.get_chairman_model(),
            "response": f"Error: Unable to generate final synthesis. {result.error or ''}",
        }
    return {"model": settings_store.get_chairman_model(), "response": text}


async def generate_conversation_title(user_query: str) -> str:
    """Short title for a new conversation."""
    title_prompt = f"""Generate a very short title (3-5 words maximum) that summarizes the following question.
The title should be concise and descriptive. Do not use quotes or punctuation in the title.

Question: {user_query}

Title:"""

    result = await invoke_llm(
        name="title_generator",
        model=resolve_adk_model(settings_store.get_title_model()),
        instruction="Reply with only a short title, nothing else.",
        user_message=title_prompt,
    )
    text = result.text
    if not text:
        return "New Conversation"

    title = text.strip().strip("\"'")
    if len(title) > 50:
        title = title[:47] + "..."
    return title


EventCallback = Callable[[str, dict[str, Any]], Awaitable[None] | None]


async def run_full_council_streaming(
    user_query: str,
    on_event: EventCallback,
) -> tuple[list, list, dict, dict]:
    """Run council stages and emit SSE-compatible events via callback."""

    async def emit(event_type: str, **payload: Any) -> None:
        data = {"type": event_type, **payload}
        result = on_event(event_type, data)
        if asyncio.iscoroutine(result):
            await result

    await emit("stage1_start")
    stage1_results, stage1_errors = await stage1_collect_responses(user_query)
    await emit("stage1_complete", data=stage1_results)

    if not stage1_results:
        err = {
            "model": "error",
            "response": _stage1_failure_message(stage1_errors),
        }
        await emit("stage3_complete", data=err)
        await emit("complete")
        return [], [], err, {"stage1_errors": stage1_errors}

    await emit("stage2_start")
    stage2_results, label_to_model = await stage2_collect_rankings(
        user_query, stage1_results
    )
    aggregate_rankings = calculate_aggregate_rankings(stage2_results, label_to_model)
    await emit(
        "stage2_complete",
        data=stage2_results,
        metadata={
            "label_to_model": label_to_model,
            "aggregate_rankings": aggregate_rankings,
        },
    )

    await emit("stage3_start")
    stage3_result = await stage3_synthesize_final(
        user_query, stage1_results, stage2_results
    )
    await emit("stage3_complete", data=stage3_result)
    await emit("complete")

    metadata = {
        "label_to_model": label_to_model,
        "aggregate_rankings": aggregate_rankings,
        "stage1_errors": stage1_errors,
    }
    return stage1_results, stage2_results, stage3_result, metadata

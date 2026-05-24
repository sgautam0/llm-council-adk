"""Invoke ADK LlmAgent instances for single-turn completions."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional

from google.adk.agents import LlmAgent
from google.adk.runners import InMemoryRunner
from google.genai import types

logger = logging.getLogger(__name__)

_APP_NAME = "llm_council_invoke"


@dataclass
class InvokeResult:
    text: Optional[str] = None
    error: Optional[str] = None


def _extract_text(event: Any) -> Optional[str]:
    if not event.content or not event.content.parts:
        return None
    parts = [
        part.text
        for part in event.content.parts
        if part.text and not getattr(part, "thought", False)
    ]
    text = "".join(parts).strip()
    return text or None


def _short_error(exc: BaseException) -> str:
    msg = str(exc).strip()
    if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
        return (
            "Gemini quota exceeded (429). Use fewer council models in Settings, "
            "wait and retry, or enable billing at https://aistudio.google.com/"
        )
    if "API key" in msg or "API_KEY" in msg:
        return "Invalid or missing API key. Check GEMINI_API_KEY in .env."
    if len(msg) > 200:
        msg = msg[:200] + "…"
    return msg or type(exc).__name__


async def invoke_llm(
    *,
    name: str,
    model: Any,
    instruction: str,
    user_message: str,
    tools: Optional[list] = None,
) -> InvokeResult:
    """
    Run a single user turn through an ADK LlmAgent.

    Returns InvokeResult with text and/or a short error message.
    """
    agent = LlmAgent(
        name=name,
        model=model,
        instruction=instruction,
        tools=tools or [],
    )
    runner = InMemoryRunner(agent=agent, app_name=_APP_NAME)

    try:
        session = await runner.session_service.create_session(
            app_name=_APP_NAME,
            user_id="council",
        )
        session_id = session.id
        final_text: Optional[str] = None

        async for event in runner.run_async(
            user_id="council",
            session_id=session_id,
            new_message=types.Content(
                role="user",
                parts=[types.Part(text=user_message)],
            ),
        ):
            if event.is_final_response():
                text = _extract_text(event)
                if text:
                    final_text = text

        if final_text:
            return InvokeResult(text=final_text)
        return InvokeResult(error="No response text from model.")

    except Exception as exc:
        err = _short_error(exc)
        logger.warning("ADK invoke failed for agent %s: %s", name, err)
        return InvokeResult(error=err)

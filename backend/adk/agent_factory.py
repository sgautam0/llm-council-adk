"""Build the ADK agent tree for LLM Council (used by adk web and documentation)."""

from __future__ import annotations

from typing import AsyncGenerator

from google.adk.agents import BaseAgent, LlmAgent, ParallelAgent, SequentialAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events.event import Event
from google.adk.events.event_actions import EventActions
from google.genai import types

from .. import settings_store
from .mcp_tools import build_mcp_toolsets
from ..ranking import (
    build_label_to_model,
    build_ranking_prompt,
    calculate_aggregate_rankings,
    parse_ranking_from_text,
)
from .models import model_slug, resolve_adk_model


class PrepareRankingAgent(BaseAgent):
    """Reads Stage 1 outputs from session state and prepares Stage 2 prompt."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        state = ctx.session.state
        user_query = state.get("user_query", "")
        stage1_results = state.get("stage1_results", [])

        if not stage1_results:
            yield Event(
                invocation_id=ctx.invocation_id,
                author=self.name,
                content=types.Content(
                    role="model",
                    parts=[types.Part(text="No Stage 1 results to rank.")],
                ),
            )
            return

        label_to_model = build_label_to_model(stage1_results)
        ranking_prompt = build_ranking_prompt(user_query, stage1_results)

        actions = EventActions(
            state_delta={
                "label_to_model": label_to_model,
                "ranking_prompt": ranking_prompt,
            }
        )
        yield Event(
            invocation_id=ctx.invocation_id,
            author=self.name,
            actions=actions,
            content=types.Content(
                role="model",
                parts=[types.Part(text="Prepared anonymized ranking prompt.")],
            ),
        )


class CollectStage1Agent(BaseAgent):
    """Collect parallel opinion outputs into stage1_results list."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        state = ctx.session.state
        stage1_results = []
        for model_id in settings_store.get_council_models():
            key = f"opinion_{model_slug(model_id)}"
            text = state.get(key)
            if text:
                stage1_results.append({"model": model_id, "response": text})

        actions = EventActions(state_delta={"stage1_results": stage1_results})
        yield Event(
            invocation_id=ctx.invocation_id,
            author=self.name,
            actions=actions,
            content=types.Content(
                role="model",
                parts=[
                    types.Part(
                        text=f"Collected {len(stage1_results)} council opinions."
                    )
                ],
            ),
        )


class CollectStage2Agent(BaseAgent):
    """Collect parallel ranking outputs and compute aggregate scores."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        state = ctx.session.state
        label_to_model = state.get("label_to_model", {})
        stage2_results = []
        for model_id in settings_store.get_council_models():
            key = f"ranking_{model_slug(model_id)}"
            text = state.get(key)
            if text:
                stage2_results.append(
                    {
                        "model": model_id,
                        "ranking": text,
                        "parsed_ranking": parse_ranking_from_text(text),
                    }
                )

        aggregate = calculate_aggregate_rankings(stage2_results, label_to_model)
        actions = EventActions(
            state_delta={
                "stage2_results": stage2_results,
                "aggregate_rankings": aggregate,
            }
        )
        yield Event(
            invocation_id=ctx.invocation_id,
            author=self.name,
            actions=actions,
            content=types.Content(
                role="model",
                parts=[
                    types.Part(text=f"Aggregated {len(stage2_results)} peer rankings.")
                ],
            ),
        )


def _council_member_agents(prefix: str, instruction: str) -> list[LlmAgent]:
    agents = []
    for model_id in settings_store.get_council_models():
        slug = model_slug(model_id)
        agents.append(
            LlmAgent(
                name=f"{prefix}_{slug}",
                model=resolve_adk_model(model_id),
                instruction=instruction,
                output_key=f"{prefix}_{slug}",
            )
        )
    return agents


def _chairman_tools() -> list:
    tools: list = []
    if settings_store.get_enable_google_search():
        from google.adk.tools.google_search_tool import GoogleSearchTool

        tools.append(GoogleSearchTool())
    tools.extend(build_mcp_toolsets())
    return tools


def build_council_root_agent() -> SequentialAgent:
    """Full ADK workflow: opinions → prepare → reviews → aggregate → chairman."""
    stage1_parallel = ParallelAgent(
        name="stage1_opinions",
        sub_agents=_council_member_agents(
            "opinion",
            "Answer the user's question clearly and accurately.",
        ),
    )

    stage2_parallel = ParallelAgent(
        name="stage2_reviews",
        sub_agents=[
            LlmAgent(
                name=f"reviewer_{model_slug(m)}",
                model=resolve_adk_model(m),
                instruction="{ranking_prompt}",
                output_key=f"ranking_{model_slug(m)}",
            )
            for m in settings_store.get_council_models()
        ],
    )

    chairman = LlmAgent(
        name="chairman",
        model=resolve_adk_model(settings_store.get_chairman_model()),
        instruction=(
            "You are the Chairman of an LLM Council. Using the user question, "
            "stage1_results, and stage2_results in session state, produce one "
            "final synthesized answer."
        ),
        tools=_chairman_tools(),
        output_key="final_response",
    )

    return SequentialAgent(
        name="llm_council",
        sub_agents=[
            stage1_parallel,
            CollectStage1Agent(name="collect_stage1"),
            PrepareRankingAgent(name="prepare_ranking"),
            stage2_parallel,
            CollectStage2Agent(name="collect_stage2"),
            chairman,
        ],
    )

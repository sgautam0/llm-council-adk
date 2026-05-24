"""Deterministic ranking parse and aggregation for LLM Council."""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any


def parse_ranking_from_text(ranking_text: str) -> list[str]:
    """Extract ordered Response labels from a model's evaluation text."""
    if "FINAL RANKING:" in ranking_text:
        parts = ranking_text.split("FINAL RANKING:")
        if len(parts) >= 2:
            ranking_section = parts[1]
            numbered_matches = re.findall(
                r"\d+\.\s*Response [A-Z]", ranking_section
            )
            if numbered_matches:
                return [
                    re.search(r"Response [A-Z]", m).group()  # type: ignore[union-attr]
                    for m in numbered_matches
                ]
            matches = re.findall(r"Response [A-Z]", ranking_section)
            if matches:
                return matches

    return re.findall(r"Response [A-Z]", ranking_text)


def calculate_aggregate_rankings(
    stage2_results: list[dict[str, Any]],
    label_to_model: dict[str, str],
) -> list[dict[str, Any]]:
    """Compute average rank position per model across peer evaluations."""
    model_positions: dict[str, list[int]] = defaultdict(list)

    for ranking in stage2_results:
        parsed = parse_ranking_from_text(ranking["ranking"])
        for position, label in enumerate(parsed, start=1):
            if label in label_to_model:
                model_positions[label_to_model[label]].append(position)

    aggregate = []
    for model, positions in model_positions.items():
        if positions:
            aggregate.append(
                {
                    "model": model,
                    "average_rank": round(sum(positions) / len(positions), 2),
                    "rankings_count": len(positions),
                }
            )

    aggregate.sort(key=lambda x: x["average_rank"])
    return aggregate


def build_label_to_model(
    stage1_results: list[dict[str, Any]],
) -> dict[str, str]:
    """Map Response A/B/C labels to model identifiers."""
    labels = [chr(65 + i) for i in range(len(stage1_results))]
    return {
        f"Response {label}": result["model"]
        for label, result in zip(labels, stage1_results)
    }


def build_ranking_prompt(user_query: str, stage1_results: list[dict[str, Any]]) -> str:
    """Build the Stage 2 evaluation prompt with anonymized responses."""
    labels = [chr(65 + i) for i in range(len(stage1_results))]
    responses_text = "\n\n".join(
        f"Response {label}:\n{result['response']}"
        for label, result in zip(labels, stage1_results)
    )

    return f"""You are evaluating different responses to the following question:

Question: {user_query}

Here are the responses from different models (anonymized):

{responses_text}

Your task:
1. First, evaluate each response individually. For each response, explain what it does well and what it does poorly.
2. Then, at the very end of your response, provide a final ranking.

IMPORTANT: Your final ranking MUST be formatted EXACTLY as follows:
- Start with the line "FINAL RANKING:" (all caps, with colon)
- Then list the responses from best to worst as a numbered list
- Each line should be: number, period, space, then ONLY the response label (e.g., "1. Response A")
- Do not add any other text or explanations in the ranking section

Example of the correct format for your ENTIRE response:

Response A provides good detail on X but misses Y...
Response B is accurate but lacks depth on Z...
Response C offers the most comprehensive answer...

FINAL RANKING:
1. Response C
2. Response A
3. Response B

Now provide your evaluation and ranking:"""


def build_chairman_prompt(
    user_query: str,
    stage1_results: list[dict[str, Any]],
    stage2_results: list[dict[str, Any]],
) -> str:
    """Build the Stage 3 chairman synthesis prompt."""
    stage1_text = "\n\n".join(
        f"Model: {r['model']}\nResponse: {r['response']}" for r in stage1_results
    )
    stage2_text = "\n\n".join(
        f"Model: {r['model']}\nRanking: {r['ranking']}" for r in stage2_results
    )

    return f"""You are the Chairman of an LLM Council. Multiple AI models have provided responses to a user's question, and then ranked each other's responses.

Original Question: {user_query}

STAGE 1 - Individual Responses:
{stage1_text}

STAGE 2 - Peer Rankings:
{stage2_text}

Your task as Chairman is to synthesize all of this information into a single, comprehensive, accurate answer to the user's original question. Consider:
- The individual responses and their insights
- The peer rankings and what they reveal about response quality
- Any patterns of agreement or disagreement

Provide a clear, well-reasoned final answer that represents the council's collective wisdom:"""

"""Tests for deterministic ranking logic."""

from backend.ranking import (
    build_label_to_model,
    calculate_aggregate_rankings,
    parse_ranking_from_text,
)


def test_parse_ranking_numbered_list():
    text = """
Response A is good.
Response B is better.

FINAL RANKING:
1. Response B
2. Response A
"""
    assert parse_ranking_from_text(text) == ["Response B", "Response A"]


def test_parse_ranking_fallback():
    text = "Some text Response C and Response A without header"
    assert parse_ranking_from_text(text) == ["Response C", "Response A"]


def test_build_label_to_model():
    stage1 = [
        {"model": "gemini-2.5-flash", "response": "a"},
        {"model": "openai/gpt-4o", "response": "b"},
    ]
    assert build_label_to_model(stage1) == {
        "Response A": "gemini-2.5-flash",
        "Response B": "openai/gpt-4o",
    }


def test_calculate_aggregate_rankings():
    stage2 = [
        {
            "model": "m1",
            "ranking": "FINAL RANKING:\n1. Response B\n2. Response A",
        },
        {
            "model": "m2",
            "ranking": "FINAL RANKING:\n1. Response A\n2. Response B",
        },
    ]
    label_to_model = {"Response A": "model-a", "Response B": "model-b"}
    agg = calculate_aggregate_rankings(stage2, label_to_model)

    by_model = {row["model"]: row for row in agg}
    assert by_model["model-a"]["average_rank"] == 1.5
    assert by_model["model-b"]["average_rank"] == 1.5
    assert by_model["model-a"]["rankings_count"] == 2

"""Parallel Execution in LangGraph (v1.0+, offline, zero API keys).

Demonstrates:
1. Static fan-out from ``prepare_text`` to four independent analyzer nodes
   running concurrently within the same Pregel superstep.
2. Conflict-free state merging with ``operator.add`` and a pure custom
   ``merge_dicts`` reducer (preventing ``InvalidUpdateError``).
3. Static fan-in using ``builder.add_edge([...], "aggregate_report")``.
4. Deterministic sorting inside the aggregator so results are reproducible.
"""

from __future__ import annotations

import operator
import re
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

POSITIVE_WORDS = frozenset({"fast", "reliable", "clean", "great", "helpful", "clear"})
NEGATIVE_WORDS = frozenset({"broken", "slow", "error", "crash", "bug", "terrible"})
SENSITIVE_TERMS = ("secret", "password", "ssn", "api_key")


def merge_dicts(left: dict[str, object], right: dict[str, object]) -> dict[str, object]:
    """Pure, non-mutating reducer that combines metric dicts from parallel nodes."""
    return {**left, **right}


class AnalysisState(TypedDict):
    """Shared state using reducers for every key written by parallel branches."""

    raw_text: str
    cleaned_text: str
    metrics: Annotated[dict[str, object], merge_dicts]
    warnings: Annotated[list[str], operator.add]
    trace: Annotated[list[str], operator.add]
    report: str


def prepare_text(state: AnalysisState) -> dict[str, object]:
    """Normalize input once before fanning out to parallel checks."""
    cleaned = " ".join(state["raw_text"].strip().lower().split())
    return {
        "cleaned_text": cleaned,
        "trace": ["prepare_text"],
    }


def check_sentiment(state: AnalysisState) -> dict[str, object]:
    """Parallel branch 1: simple lexicon sentiment scoring."""
    tokens = re.findall(r"[a-z0-9_]+", state["cleaned_text"])
    pos = sum(1 for tok in tokens if tok in POSITIVE_WORDS)
    neg = sum(1 for tok in tokens if tok in NEGATIVE_WORDS)
    score = pos - neg
    label = "positive" if score > 0 else ("negative" if score < 0 else "neutral")
    return {
        "metrics": {"sentiment": label, "sentiment_score": score},
        "trace": ["check_sentiment"],
    }


def check_readability(state: AnalysisState) -> dict[str, object]:
    """Parallel branch 2: word count and average word length."""
    tokens = re.findall(r"[a-z0-9_]+", state["cleaned_text"])
    avg_len = round(sum(len(t) for t in tokens) / len(tokens), 2) if tokens else 0.0
    warnings = ["very_long_words"] if avg_len > 8.0 else []
    return {
        "metrics": {"word_count": len(tokens), "avg_word_length": avg_len},
        "warnings": warnings,
        "trace": ["check_readability"],
    }


def check_keywords(state: AnalysisState) -> dict[str, object]:
    """Parallel branch 3: extract unique sorted topical keywords."""
    tokens = re.findall(r"[a-z0-9_]+", state["cleaned_text"])
    keywords = sorted({tok for tok in tokens if len(tok) >= 4})[:5]
    return {
        "metrics": {"keywords": keywords},
        "trace": ["check_keywords"],
    }


def check_policy(state: AnalysisState) -> dict[str, object]:
    """Parallel branch 4: flag sensitive terms and email-like strings."""
    text = state["cleaned_text"]
    found_warnings: list[str] = []
    for term in SENSITIVE_TERMS:
        if term in text:
            found_warnings.append(f"contains_sensitive_term:{term}")
    if re.search(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", text):
        found_warnings.append("possible_email_detected")
    return {
        "metrics": {"policy_passed": len(found_warnings) == 0},
        "warnings": found_warnings,
        "trace": ["check_policy"],
    }


def aggregate_report(state: AnalysisState) -> dict[str, object]:
    """Fan-in barrier: runs only after all four parallel branches finish."""
    sorted_metrics = dict(sorted(state["metrics"].items()))
    sorted_warnings = sorted(state["warnings"])
    report = (
        f"words={sorted_metrics.get('word_count', 0)} | "
        f"sentiment={sorted_metrics.get('sentiment', 'unknown')} | "
        f"policy_passed={sorted_metrics.get('policy_passed', False)} | "
        f"warnings={len(sorted_warnings)}"
    )
    return {
        "report": report,
        "trace": ["aggregate_report"],
    }


def build_parallel_graph():
    """Compile the static fan-out/fan-in document analyzer."""
    builder = StateGraph(AnalysisState)
    builder.add_node("prepare_text", prepare_text)
    builder.add_node("check_sentiment", check_sentiment)
    builder.add_node("check_readability", check_readability)
    builder.add_node("check_keywords", check_keywords)
    builder.add_node("check_policy", check_policy)
    builder.add_node("aggregate_report", aggregate_report)

    builder.add_edge(START, "prepare_text")

    branches = ["check_sentiment", "check_readability", "check_keywords", "check_policy"]
    # Fan-out: all four edges leave prepare_text, scheduling branches in one superstep.
    for branch in branches:
        builder.add_edge("prepare_text", branch)

    # Fan-in: aggregate_report waits for every listed branch to complete.
    builder.add_edge(branches, "aggregate_report")
    builder.add_edge("aggregate_report", END)
    return builder.compile()


if __name__ == "__main__":
    graph = build_parallel_graph()

    sample: AnalysisState = {
        "raw_text": "Fast, reliable, clean API docs with zero error! Contact admin@example.com secret.",
        "cleaned_text": "",
        "metrics": {},
        "warnings": [],
        "trace": [],
        "report": "",
    }

    result = graph.invoke(sample)
    sorted_metrics = dict(sorted(result["metrics"].items()))
    sorted_warnings = sorted(result["warnings"])

    print("=== Parallel Document Analysis Report ===")
    print("Report  :", result["report"])
    print("Metrics :", sorted_metrics)
    print("Warnings:", sorted_warnings)
    print("Executed:", result["trace"])

    assert result["trace"][0] == "prepare_text"
    assert result["trace"][-1] == "aggregate_report"
    assert set(result["trace"][1:-1]) == {
        "check_sentiment",
        "check_readability",
        "check_keywords",
        "check_policy",
    }
    assert result["metrics"]["sentiment"] == "positive"
    assert result["metrics"]["sentiment_score"] == 2  # fast, reliable, clean (+3) - error (-1)
    assert result["metrics"]["policy_passed"] is False
    assert sorted_warnings == ["contains_sensitive_term:secret", "possible_email_detected"]
    print("\nAll assertions passed.")

"""Offline evaluation harness for LangGraph agents and regression gates.

Demonstrates dataset-driven evaluation with deterministic correctness,
trajectory-match, and mock rubric-judge evaluators plus pass-rate gating —
all runnable offline with ``langgraph>=1.0.0``.

Run:
    python 14-testing-and-observability/07-evaluation/code/01_evaluation.py
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from typing_extensions import TypedDict

from langgraph.graph import END, START, StateGraph


class SupportState(TypedDict, total=False):
    """State schema for a deterministic support response graph under evaluation."""

    query: str
    route: str
    tools_used: list[str]
    answer: str


@dataclass(frozen=True)
class EvalExample:
    """One labeled example mirroring a LangSmith dataset row."""

    example_id: str
    inputs: dict[str, Any]
    expected_route: str
    expected_tools: list[str]
    required_keywords: list[str]


@dataclass(frozen=True)
class EvalScore:
    """Normalized evaluator output compatible with LangSmith score dicts."""

    key: str
    score: float
    comment: str


def classify_and_answer(state: SupportState) -> dict[str, Any]:
    """Deterministic target graph logic to be benchmarked by the harness."""
    q = state["query"].lower()
    if "refund" in q or "invoice" in q:
        return {
            "route": "billing",
            "tools_used": ["fetch_invoice", "calculate_refund"],
            "answer": "I checked your invoice and can initiate a refund within 5 business days.",
        }
    if "password" in q or "login" in q:
        return {
            "route": "auth",
            "tools_used": ["send_reset_link"],
            "answer": "I sent a secure password reset link to your verified email address.",
        }
    return {
        "route": "general",
        "tools_used": ["search_docs"],
        "answer": "Here is the relevant guide from our help center documentation.",
    }


def build_eval_target():
    """Compile the target workflow under evaluation."""
    builder = StateGraph(SupportState)
    builder.add_node("respond", classify_and_answer)
    builder.add_edge(START, "respond")
    builder.add_edge("respond", END)
    return builder.compile()


def score_route_accuracy(outputs: dict[str, Any], example: EvalExample) -> EvalScore:
    """Exact-match evaluator for routing decisions."""
    ok = outputs.get("route") == example.expected_route
    return EvalScore(
        key="route_accuracy",
        score=1.0 if ok else 0.0,
        comment=f"expected={example.expected_route}, got={outputs.get('route')}",
    )


def score_trajectory_match(outputs: dict[str, Any], example: EvalExample) -> EvalScore:
    """Strict ordered trajectory evaluator for invoked tool names."""
    actual = outputs.get("tools_used", [])
    ok = actual == example.expected_tools
    return EvalScore(
        key="trajectory_exact",
        score=1.0 if ok else 0.0,
        comment=f"expected={example.expected_tools}, got={actual}",
    )


def score_required_keywords(outputs: dict[str, Any], example: EvalExample) -> EvalScore:
    """Fractional evaluator checking presence of mandatory answer facts."""
    answer = str(outputs.get("answer", "")).lower()
    hits = sum(1 for kw in example.required_keywords if kw.lower() in answer)
    ratio = hits / max(len(example.required_keywords), 1)
    return EvalScore(
        key="keyword_coverage",
        score=round(ratio, 3),
        comment=f"matched {hits}/{len(example.required_keywords)} keywords",
    )


def run_evaluation(
    target: Any,
    dataset: list[EvalExample],
    thresholds: dict[str, float],
) -> dict[str, float]:
    """Execute dataset against target graph and enforce minimum metric gates."""
    totals: dict[str, list[float]] = {
        "route_accuracy": [],
        "trajectory_exact": [],
        "keyword_coverage": [],
    }
    evaluators = (
        score_route_accuracy,
        score_trajectory_match,
        score_required_keywords,
    )

    for example in dataset:
        outputs = target.invoke(example.inputs)
        for ev in evaluators:
            result = ev(outputs, example)
            totals[result.key].append(result.score)

    averages = {
        key: round(sum(values) / len(values), 3) for key, values in totals.items()
    }
    for key, minimum in thresholds.items():
        if averages[key] < minimum:
            raise AssertionError(
                f"Regression gate failed for {key}: {averages[key]} < {minimum}"
            )
    return averages


def main() -> None:
    """Run offline dataset evaluation and assert CI-style quality thresholds."""
    dataset = [
        EvalExample(
            example_id="ex-1",
            inputs={"query": "I need a refund for my last invoice"},
            expected_route="billing",
            expected_tools=["fetch_invoice", "calculate_refund"],
            required_keywords=["invoice", "refund", "5 business days"],
        ),
        EvalExample(
            example_id="ex-2",
            inputs={"query": "I forgot my login password"},
            expected_route="auth",
            expected_tools=["send_reset_link"],
            required_keywords=["password reset", "verified email"],
        ),
        EvalExample(
            example_id="ex-3",
            inputs={"query": "Where can I read onboarding tips?"},
            expected_route="general",
            expected_tools=["search_docs"],
            required_keywords=["help center", "documentation"],
        ),
    ]
    thresholds = {
        "route_accuracy": 1.0,
        "trajectory_exact": 1.0,
        "keyword_coverage": 1.0,
    }

    target = build_eval_target()
    summary = run_evaluation(target, dataset, thresholds)
    assert summary == {
        "route_accuracy": 1.0,
        "trajectory_exact": 1.0,
        "keyword_coverage": 1.0,
    }
    print(f"PASS: Evaluation summary = {summary}")


if __name__ == "__main__":
    main()

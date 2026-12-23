"""Reference solutions for Module 16 / 04 — Coding Challenges.

Runs completely offline with zero API keys (langgraph >= 1.0.0).
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph


# ---------------------------------------------------------------------------
# Challenge 1: Bounded Evaluator-Optimizer Writer
# ---------------------------------------------------------------------------
class WriterOutput(TypedDict):
    draft: str
    score: float
    attempts: int
    status: str


class WriterState(WriterOutput):
    topic: str
    max_attempts: int
    force_low_score: bool


def generate_draft(state: WriterState) -> dict:
    attempt = state["attempts"] + 1
    draft = f"Draft v{attempt} about {state['topic']}"
    return {"draft": draft, "attempts": attempt}


def evaluate_draft(state: WriterState) -> dict:
    # Deterministic rubric: succeeds on attempt 2 unless force_low_score=True.
    if state["force_low_score"]:
        return {"score": 0.4}
    score = 0.6 if state["attempts"] < 2 else 0.9
    return {"score": score}


def route_after_eval(state: WriterState) -> Literal["generate", "accept", "escalate"]:
    if state["score"] >= 0.8:
        return "accept"
    if state["attempts"] >= state["max_attempts"]:
        return "escalate"
    return "generate"


def accept_draft(state: WriterState) -> dict:
    return {"status": "accepted"}


def escalate_draft(state: WriterState) -> dict:
    return {"status": "needs_human_review"}


def build_writer_graph():
    builder = StateGraph(WriterState, output_schema=WriterOutput)
    builder.add_node("generate", generate_draft)
    builder.add_node("evaluate", evaluate_draft)
    builder.add_node("accept", accept_draft)
    builder.add_node("escalate", escalate_draft)

    builder.add_edge(START, "generate")
    builder.add_edge("generate", "evaluate")
    builder.add_conditional_edges(
        "evaluate",
        route_after_eval,
        {"generate": "generate", "accept": "accept", "escalate": "escalate"},
    )
    builder.add_edge("accept", END)
    builder.add_edge("escalate", END)
    return builder.compile()


# ---------------------------------------------------------------------------
# Challenge 2: Fault-Tolerant Parallel Aggregator
# ---------------------------------------------------------------------------
class AggregatorState(TypedDict):
    query: str
    results: Annotated[list[str], operator.add]
    errors: Annotated[list[str], operator.add]
    summary: str


def source_a(state: AggregatorState) -> dict:
    return {"results": [f"api_a({state['query']})"]}


def source_b(state: AggregatorState) -> dict:
    """Simulates a transient upstream timeout captured gracefully."""
    try:
        raise TimeoutError("upstream timeout")
    except TimeoutError as exc:
        return {"errors": [f"api_b: {exc}"]}


def source_c(state: AggregatorState) -> dict:
    return {"results": [f"api_c({state['query']})"]}


def aggregate(state: AggregatorState) -> dict:
    return {
        "summary": (
            f"Aggregated {len(state['results'])} ok sources, "
            f"{len(state['errors'])} failed: errors={state['errors']}"
        )
    }


def build_aggregator_graph():
    builder = StateGraph(AggregatorState)
    builder.add_node("source_a", source_a)
    builder.add_node("source_b", source_b)
    builder.add_node("source_c", source_c)
    builder.add_node("aggregate", aggregate)

    builder.add_edge(START, "source_a")
    builder.add_edge(START, "source_b")
    builder.add_edge(START, "source_c")
    builder.add_edge(["source_a", "source_b", "source_c"], "aggregate")
    builder.add_edge("aggregate", END)
    return builder.compile()


def main() -> None:
    writer = build_writer_graph()
    ok = writer.invoke(
        {"topic": "LangGraph", "draft": "", "score": 0.0, "attempts": 0, "status": "", "max_attempts": 3, "force_low_score": False}
    )
    assert ok["status"] == "accepted" and ok["attempts"] == 2
    print(f"[Challenge 1] Passed after {ok['attempts']} attempts: score={ok['score']:.2f}, status='{ok['status']}'")

    fb = writer.invoke(
        {"topic": "LangGraph", "draft": "", "score": 0.0, "attempts": 0, "status": "", "max_attempts": 2, "force_low_score": True}
    )
    assert fb["status"] == "needs_human_review" and fb["attempts"] == 2
    print(f"[Challenge 1] Fallback after max_attempts={fb['attempts']}: score={fb['score']:.2f}, status='{fb['status']}'")

    agg = build_aggregator_graph()
    agg_res = agg.invoke({"query": "status", "results": [], "errors": [], "summary": ""})
    assert len(agg_res["results"]) == 2
    assert agg_res["errors"] == ["api_b: upstream timeout"]
    print(f"[Challenge 2] {agg_res['summary']}")

    print("All coding challenges passed!")


if __name__ == "__main__":
    main()

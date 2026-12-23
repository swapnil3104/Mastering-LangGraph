"""Runnable offline Multi-Agent Design Patterns capstone (langgraph >= 1.0.0).

Composes five battle-tested patterns into one clean hybrid architecture
with zero API keys or network calls:
    1. Router: simple query -> fast_answer -> END; complex -> parallel debate.
    2. Parallel Debate (Send): pro_advocate and risk_advocate run independently.
    3. Arbiter: synthesizes balanced recommendation from merged arguments.
    4. Evaluator-Optimizer: bounded rubric loop (score >= 0.85 or max_revisions).
    5. Risk / HITL Gate: flags high-risk production decisions for human sign-off.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send


class DebateArgument(TypedDict):
    """Structured argument contributed independently during parallel debate."""

    stance: str
    summary: str


def merge_arguments(
    existing: list[DebateArgument],
    incoming: list[DebateArgument],
) -> list[DebateArgument]:
    """Pure, deterministic, deduplicating reducer sorted by stance."""
    by_stance = {arg["stance"]: arg for arg in existing}
    for arg in incoming:
        by_stance[arg["stance"]] = arg
    return [by_stance[k] for k in sorted(by_stance)]


class AdvocatePayload(TypedDict):
    """Minimal isolated input delivered to each Send() debate advocate."""

    topic: str
    stance: Literal["pro", "risk"]


class DesignState(TypedDict):
    """Shared state spanning router, debate, arbiter, evaluator, and risk gate."""

    query: str
    complexity: Literal["simple", "complex", ""]
    arguments: Annotated[list[DebateArgument], merge_arguments]
    draft: str
    score: float
    feedback: str
    revision: int
    max_revisions: int
    requires_human_approval: bool
    final_output: str
    trace: Annotated[list[str], operator.add]


def router_node(state: DesignState) -> dict[str, object]:
    """Classify request complexity to route simple queries to the cheap fast path."""
    q = state["query"].lower()
    is_complex = any(k in q for k in ("migrate", "migration", "architecture", "decide"))
    complexity: Literal["simple", "complex"] = "complex" if is_complex else "simple"
    return {
        "complexity": complexity,
        "trace": [f"router->{complexity}"],
    }


def route_after_router(state: DesignState) -> list[Send] | Literal["fast_answer"]:
    """Fan out independent debate advocates in parallel or take the fast path."""
    if state["complexity"] == "simple":
        return "fast_answer"
    return [
        Send("debate_advocate", {"topic": state["query"], "stance": "pro"}),
        Send("debate_advocate", {"topic": state["query"], "stance": "risk"}),
    ]


def fast_answer_node(state: DesignState) -> dict[str, object]:
    """Low-latency, low-cost answer path for simple requests."""
    return {
        "final_output": f"Fast Answer: {state['query']} -> See standard quickstart docs.",
        "score": 1.0,
        "requires_human_approval": False,
        "trace": ["fast_answer:done"],
    }


def debate_advocate_node(payload: AdvocatePayload) -> dict[str, object]:
    """Independent advocate contributing either benefits or risks without groupthink."""
    if payload["stance"] == "pro":
        arg: DebateArgument = {
            "stance": "pro",
            "summary": "Managed Postgres cuts ops toil by 40% and improves PITR reliability.",
        }
    else:
        arg = {
            "stance": "risk",
            "summary": "Migration downtime risk and vendor lock-in require rollback plan.",
        }
    return {
        "arguments": [arg],
        "trace": [f"advocate:{payload['stance']}"],
    }


def arbiter_node(state: DesignState) -> dict[str, object]:
    """Neutral synthesizer incorporating merged debate arguments and rubric feedback."""
    rev = state["revision"] + 1
    pro = next((a["summary"] for a in state["arguments"] if a["stance"] == "pro"), "")
    risk = next((a["summary"] for a in state["arguments"] if a["stance"] == "risk"), "")

    if state["feedback"]:
        # Second pass resolves evaluator critique cleanly.
        draft = (
            f"Pros: {pro}\n"
            f"Risks: {risk}\n"
            f"Recommendation: Proceed via phased blue-green cutover after human sign-off."
        )
    else:
        # Initial draft intentionally omits Recommendation to demonstrate 1 critique loop.
        draft = f"Pros: {pro}\nRisks: {risk}"

    return {
        "draft": draft,
        "revision": rev,
        "trace": [f"arbiter:v{rev}"],
    }


def evaluator_node(
    state: DesignState,
) -> Command[Literal["arbiter", "risk_gate"]]:
    """Deterministic rubric evaluator with bounded revision loop."""
    draft = state["draft"]
    checks = [
        ("Pros:", 0.35),
        ("Risks:", 0.35),
        ("Recommendation:", 0.30),
    ]
    score = sum(weight for label, weight in checks if label in draft)
    missing = [label for label, _ in checks if label not in draft]

    if score >= 0.85:
        return Command(
            update={
                "score": score,
                "feedback": "",
                "trace": [f"evaluator:pass({score:.2f})"],
            },
            goto="risk_gate",
        )

    if state["revision"] < state["max_revisions"]:
        return Command(
            update={
                "score": score,
                "feedback": f"Missing required sections: {missing}",
                "trace": [f"evaluator:revise({score:.2f})"],
            },
            goto="arbiter",
        )

    return Command(
        update={
            "score": score,
            "feedback": f"Max revisions reached; missing {missing}",
            "trace": [f"evaluator:cap_stop({score:.2f})"],
        },
        goto="risk_gate",
    )


def risk_gate_node(state: DesignState) -> dict[str, object]:
    """Explicit safety gate flagging irreversible production changes for HITL review."""
    q = state["query"].lower()
    high_risk = any(k in q for k in ("production", "migrate", "delete", "payout"))
    tag = "hitl_required" if high_risk else "auto_approved"
    return {
        "requires_human_approval": high_risk,
        "final_output": state["draft"],
        "trace": [f"risk_gate:{tag}"],
    }


def build_capstone_graph():
    builder = StateGraph(DesignState)
    builder.add_node("router", router_node)
    builder.add_node("fast_answer", fast_answer_node)
    builder.add_node("debate_advocate", debate_advocate_node)
    builder.add_node("arbiter", arbiter_node)
    builder.add_node("evaluator", evaluator_node)
    builder.add_node("risk_gate", risk_gate_node)

    builder.add_edge(START, "router")
    builder.add_conditional_edges(
        "router",
        route_after_router,
        ["fast_answer", "debate_advocate"],
    )
    builder.add_edge("fast_answer", END)
    builder.add_edge("debate_advocate", "arbiter")
    builder.add_edge("arbiter", "evaluator")
    builder.add_edge("risk_gate", END)
    return builder.compile()


def _base_state(query: str, max_revisions: int = 2) -> DesignState:
    return {
        "query": query,
        "complexity": "",
        "arguments": [],
        "draft": "",
        "score": 0.0,
        "feedback": "",
        "revision": 0,
        "max_revisions": max_revisions,
        "requires_human_approval": False,
        "final_output": "",
        "trace": [],
    }


def main() -> None:
    """Validate fast path, parallel debate + arbiter + evaluator loop, and HITL gate."""
    graph = build_capstone_graph()

    # 1. Fast path for simple query.
    fast = graph.invoke(_base_state("What is a LangGraph reducer?"))
    assert fast["complexity"] == "simple"
    assert fast["requires_human_approval"] is False
    assert fast["trace"] == ["router->simple", "fast_answer:done"]

    # 2. Full hybrid pipeline for high-stakes decision.
    deep = graph.invoke(
        _base_state("Should we migrate production database to managed Postgres?"),
        config={"recursion_limit": 20, "max_concurrency": 4},
    )
    assert deep["complexity"] == "complex"
    assert [a["stance"] for a in deep["arguments"]] == ["pro", "risk"]
    assert deep["revision"] == 2
    assert abs(deep["score"] - 1.0) < 1e-9
    assert deep["requires_human_approval"] is True
    assert "Recommendation:" in deep["final_output"]
    assert "evaluator:revise(0.70)" in deep["trace"]
    assert "evaluator:pass(1.00)" in deep["trace"]
    assert deep["trace"][-1] == "risk_gate:hitl_required"

    # 3. Verify evaluator cap stops cleanly when max_revisions=1.
    capped = graph.invoke(
        _base_state("Should we migrate production database?", max_revisions=1),
        config={"recursion_limit": 20},
    )
    assert capped["revision"] == 1
    assert abs(capped["score"] - 0.70) < 1e-9
    assert "evaluator:cap_stop(0.70)" in capped["trace"]

    print("=== Multi-Agent Design Patterns Capstone Demo (Offline) ===")
    print("Fast path trace:", " -> ".join(fast["trace"]))
    print("Deep path trace:", " -> ".join(deep["trace"]))
    print("Debate arguments merged:", len(deep["arguments"]))
    print("HITL approval required?", deep["requires_human_approval"])
    print(f"\nSynthesized Decision (score={deep['score']:.2f}, rev={deep['revision']}):")
    print(deep["final_output"])
    print("\nCapped-Run Trace Event:", capped["trace"][-2])
    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()

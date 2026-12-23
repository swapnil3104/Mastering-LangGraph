"""Lesson 08: Agent Reflection — Generator <-> Critic Rubric Refinement Loop.

Demonstrates the Evaluator-Optimizer / Reflection pattern in LangGraph >=1.0.0:
- `generator` drafts and revises a release note based on explicit feedback.
- `critic` evaluates the draft against concrete, deterministic rubric checks.
- `Command[Literal["generator", "__end__"]]` stops on pass or `max_revisions`.

Runs completely offline with zero API keys or network access.
"""

from __future__ import annotations

import operator
import re
from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


# ---------------------------------------------------------------------------
# State schema
# ---------------------------------------------------------------------------
class ReflectionState(TypedDict):
    """State tracking draft evolution, rubric feedback, and revision history."""

    service: str
    draft: str
    issues: list[str]
    score: int
    max_score: int
    revision: int
    max_revisions: int
    history: Annotated[list[dict[str, Any]], operator.add]


# ---------------------------------------------------------------------------
# Generator and Critic nodes
# ---------------------------------------------------------------------------
def generator_node(state: ReflectionState) -> dict[str, Any]:
    """Produce initial draft (rev 1) or revise using actionable critic issues."""
    rev = state["revision"] + 1
    svc = state["service"]

    if rev == 1:
        # Intentionally terse first draft missing version & rollback info.
        draft = f"Updated {svc} service with faster query handling."
    else:
        # Revise directly addressing critic issues.
        parts = [f"Released {svc}"]
        if any("version" in issue for issue in state["issues"]):
            parts.append("v2.4.1")
        parts.append("with query caching.")
        if any("Rollback" in issue for issue in state["issues"]):
            parts.append("Rollback: redeploy v2.4.0.")
        draft = " ".join(parts)

    return {"draft": draft, "revision": rev}


def evaluate_release_note(draft: str) -> list[str]:
    """Deterministic 3-point rubric returning actionable failure reasons."""
    issues: list[str] = []
    if len(draft) < 40:
        issues.append("draft too short (must be >= 40 chars)")
    if not re.search(r"\bv\d+\.\d+\.\d+\b", draft):
        issues.append("missing semantic version (e.g., v2.4.1)")
    if "Rollback:" not in draft:
        issues.append("missing Rollback: instruction")
    return issues


def critic_node(
    state: ReflectionState,
) -> Command[Literal["generator", "__end__"]]:
    """Score the draft and decide whether to loop back or accept."""
    issues = evaluate_release_note(state["draft"])
    max_score = 3
    score = max_score - len(issues)

    entry = {
        "revision": state["revision"],
        "score": score,
        "max_score": max_score,
        "issues": issues,
        "draft": state["draft"],
    }
    update: dict[str, Any] = {
        "issues": issues,
        "score": score,
        "max_score": max_score,
        "history": [entry],
    }

    if not issues or state["revision"] >= state["max_revisions"]:
        return Command(update=update, goto=END)
    return Command(update=update, goto="generator")


def build_reflection_graph() -> Any:
    """Compile the Generator <-> Critic reflection loop."""
    builder = StateGraph(ReflectionState)
    builder.add_node("generator", generator_node)
    builder.add_node("critic", critic_node)

    builder.add_edge(START, "generator")
    builder.add_edge("generator", "critic")
    # critic routes dynamically via Command[Literal["generator", "__end__"]].
    return builder.compile()


def main() -> None:
    """Run the offline reflection loop and assert iterative improvement."""
    graph = build_reflection_graph()
    result = graph.invoke(
        {
            "service": "search",
            "draft": "",
            "issues": [],
            "score": 0,
            "max_score": 3,
            "revision": 0,
            "max_revisions": 3,
            "history": [],
        },
        config={"recursion_limit": 15},
    )

    for entry in result["history"]:
        print(
            f"Rev {entry['revision']} | score={entry['score']}/{entry['max_score']} "
            f"| issues={entry['issues']}"
        )
    print(f"\nFinal draft (rev {result['revision']}): {result['draft']}")

    assert result["revision"] == 2
    assert result["score"] == 3
    assert result["issues"] == []
    assert result["history"][0]["score"] < result["history"][1]["score"]
    assert "v2.4.1" in result["draft"]
    assert "Rollback:" in result["draft"]

    print("All assertions passed.")


if __name__ == "__main__":
    main()

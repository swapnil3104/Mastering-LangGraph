"""Runnable offline Multi-Agent Fundamentals example (langgraph >= 1.0.0).

Demonstrates a minimal, context-scoped 3-agent team built on LangGraph's
StateGraph runtime with zero API keys or network calls:
    researcher -> writer -> reviewer --(revise, bounded)--> writer
                                     \\--(approve)----------> END

Key concepts illustrated:
    1. Typed shared state with pure reducers (operator.add).
    2. Explicit role separation (distinct responsibilities and outputs).
    3. Structured handoff payloads instead of dumping raw scratchpads.
    4. Atomic state update + dynamic routing via Command(update=..., goto=...).
    5. Bounded evaluator-optimizer loop preventing infinite cycling.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class HandoffArtifact(TypedDict):
    """Structured message passed between specialized agents."""

    sender: str
    recipient: str
    summary: str
    key_points: list[str]


class TeamState(TypedDict):
    """Shared graph state visible to the coordinating multi-agent pipeline."""

    topic: str
    research_notes: list[str]
    draft: str
    feedback: str
    revision_count: int
    max_revisions: int
    approved: bool
    artifacts: Annotated[list[HandoffArtifact], operator.add]
    trace: Annotated[list[str], operator.add]


def researcher_node(state: TeamState) -> dict[str, object]:
    """Gather distilled findings while keeping raw lookup noise local."""
    topic = state["topic"]
    # Simulated local raw documents (intentionally NOT written into TeamState).
    raw_documents = [
        f"NOISE: unrelated header about {topic}",
        f"{topic} reduces context rot by isolating specialist scratchpads.",
        f"{topic} enables per-role tool scoping and cheaper model tiering.",
        f"{topic} requires explicit reducers and loop guards for safety.",
    ]
    distilled = [doc for doc in raw_documents if not doc.startswith("NOISE:")]
    artifact: HandoffArtifact = {
        "sender": "researcher",
        "recipient": "writer",
        "summary": f"Distilled {len(distilled)} verified facts on {topic}.",
        "key_points": distilled,
    }
    return {
        "research_notes": distilled,
        "artifacts": [artifact],
        "trace": ["researcher:distilled_facts"],
    }


def writer_node(state: TeamState) -> dict[str, object]:
    """Draft or revise a concise brief using distilled findings and feedback."""
    revision = state["revision_count"] + 1
    bullets = "\n".join(f"- {fact}" for fact in state["research_notes"])
    if state["feedback"]:
        # Second+ pass incorporates reviewer feedback deterministically.
        draft = (
            f"# {state['topic']} (Revision {revision})\n\n"
            f"Summary: Architectural overview addressing reviewer feedback.\n\n"
            f"{bullets}\n\n"
            f"Trade-offs: Higher token cost and latency; add recursion limits."
        )
    else:
        # Initial draft intentionally omits trade-offs to trigger 1 review loop.
        draft = (
            f"# {state['topic']} (Revision {revision})\n\n"
            f"Summary: Architectural overview.\n\n"
            f"{bullets}"
        )

    artifact: HandoffArtifact = {
        "sender": "writer",
        "recipient": "reviewer",
        "summary": f"Submitted draft revision {revision}.",
        "key_points": [f"length={len(draft)}", f"revision={revision}"],
    }
    return {
        "draft": draft,
        "revision_count": revision,
        "artifacts": [artifact],
        "trace": [f"writer:draft_v{revision}"],
    }


def reviewer_node(
    state: TeamState,
) -> Command[Literal["writer", "__end__"]]:
    """Check quality rubric and atomically approve or request a bounded revision."""
    draft = state["draft"]
    has_tradeoffs = "Trade-offs:" in draft
    can_revise = state["revision_count"] < state["max_revisions"]

    if has_tradeoffs:
        artifact: HandoffArtifact = {
            "sender": "reviewer",
            "recipient": "user",
            "summary": "Approved draft: rubric satisfied.",
            "key_points": ["accuracy=ok", "trade_offs=present"],
        }
        return Command(
            update={
                "approved": True,
                "feedback": "",
                "artifacts": [artifact],
                "trace": [f"reviewer:approved_v{state['revision_count']}"],
            },
            goto=END,
        )

    if can_revise:
        feedback = "Add a brief 'Trade-offs:' section covering cost, latency, and guards."
        artifact = {
            "sender": "reviewer",
            "recipient": "writer",
            "summary": "Revision requested: missing trade-offs section.",
            "key_points": [feedback],
        }
        return Command(
            update={
                "approved": False,
                "feedback": feedback,
                "artifacts": [artifact],
                "trace": [f"reviewer:revise_v{state['revision_count']}"],
            },
            goto="writer",
        )

    # Hard ceiling reached: terminate gracefully rather than looping forever.
    artifact = {
        "sender": "reviewer",
        "recipient": "user",
        "summary": "Stopped at max_revisions without full rubric match.",
        "key_points": ["status=budget_exhausted"],
    }
    return Command(
        update={
            "approved": False,
            "feedback": "Max revisions reached.",
            "artifacts": [artifact],
            "trace": ["reviewer:max_revisions_stop"],
        },
        goto=END,
    )


def build_team_graph():
    """Compile the offline 3-agent fundamentals graph."""
    builder = StateGraph(TeamState)
    builder.add_node("researcher", researcher_node)
    builder.add_node("writer", writer_node)
    builder.add_node("reviewer", reviewer_node)

    builder.add_edge(START, "researcher")
    builder.add_edge("researcher", "writer")
    builder.add_edge("writer", "reviewer")
    # Note: reviewer routes dynamically via Command(goto=...) to "writer" or END.
    return builder.compile()


def main() -> None:
    """Run happy-path and budget-ceiling scenarios and validate invariants."""
    graph = build_team_graph()

    initial_state: TeamState = {
        "topic": "Multi-Agent Systems",
        "research_notes": [],
        "draft": "",
        "feedback": "",
        "revision_count": 0,
        "max_revisions": 2,
        "approved": False,
        "artifacts": [],
        "trace": [],
    }
    result = graph.invoke(initial_state, config={"recursion_limit": 12})

    assert result["approved"] is True
    assert result["revision_count"] == 2
    assert "Trade-offs:" in result["draft"]
    assert all(not n.startswith("NOISE:") for n in result["research_notes"])
    assert result["trace"] == [
        "researcher:distilled_facts",
        "writer:draft_v1",
        "reviewer:revise_v1",
        "writer:draft_v2",
        "reviewer:approved_v2",
    ]
    assert len(result["artifacts"]) == 5

    # Verify bounded stop when max_revisions=1 prevents infinite cycling.
    capped_state: TeamState = {**initial_state, "max_revisions": 1}
    capped_result = graph.invoke(capped_state, config={"recursion_limit": 12})
    assert capped_result["approved"] is False
    assert capped_result["revision_count"] == 1
    assert capped_result["trace"][-1] == "reviewer:max_revisions_stop"

    print("=== Multi-Agent Fundamentals Demo (Offline) ===")
    print("Trace:", " -> ".join(result["trace"]))
    print("Artifacts exchanged:", len(result["artifacts"]))
    print("\nApproved Draft:\n" + result["draft"])
    print("\nCapped-Run Last Trace Event:", capped_result["trace"][-1])
    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()

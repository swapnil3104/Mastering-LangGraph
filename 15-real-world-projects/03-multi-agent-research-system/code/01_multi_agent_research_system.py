"""Offline-runnable Multi-Agent Research System capstone using LangGraph >= 1.0.0.

Demonstrates:
- Hierarchical Supervisor routing with ``Command(goto=..., update=...)``.
- Four compiled specialist subgraphs: researcher, analyst, writer, critic.
- Schema isolation via wrapper node (researcher) with internal ``Send`` fan-out.
- Draft/critique version tracking and bounded rewrite loop.
- Shared append-only ``handoff_log`` ledger and global ``max_steps`` circuit breaker.

No API keys or network access required.
Run:
    pip install "langgraph>=1.0.0"
    python 15-real-world-projects/03-multi-agent-research-system/code/01_multi_agent_research_system.py
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send


class OrchestratorState(TypedDict):
    topic: str
    research_notes: list[dict[str, str]]
    analysis: dict[str, Any]
    draft: str
    draft_version: int
    critique: dict[str, Any]
    critiqued_version: int
    revision_count: int
    max_revisions: int
    step_count: int
    max_steps: int
    final_brief: str
    handoff_log: Annotated[list[str], operator.add]


class ResearcherState(TypedDict):
    """Isolated private state for the researcher subgraph."""

    topic: str
    angles: list[str]
    raw_notes: Annotated[list[dict[str, str]], operator.add]
    research_notes: list[dict[str, str]]
    handoff_log: Annotated[list[str], operator.add]


class AngleWorkerState(TypedDict):
    topic: str
    angle: str


# ---------- Researcher Subgraph (isolated schema + internal Send fan-out) ----------

ANGLE_FINDINGS: dict[str, str] = {
    "technical": "Explicit state graphs simplify checkpointing, retries, and cycle termination compared to ad-hoc loops.",
    "adoption": "Teams adopt orchestrators fastest when nodes stay pure, typed, and testable offline with fake LLMs.",
    "risks": "Unbounded multi-agent chatter increases latency, token cost, and debugging complexity if unguarded.",
}


def plan_angles(state: ResearcherState) -> dict[str, Any]:
    return {"angles": ["technical", "adoption", "risks"]}


def fan_out_angles(state: ResearcherState) -> list[Send]:
    return [
        Send("gather_angle", {"topic": state["topic"], "angle": angle})
        for angle in state["angles"]
    ]


def gather_angle(state: AngleWorkerState) -> dict[str, Any]:
    angle = state["angle"]
    note = {
        "angle": angle,
        "finding": ANGLE_FINDINGS[angle],
        "source": f"kb://{angle}-brief",
    }
    return {
        "raw_notes": [note],
        "handoff_log": [f"researcher[{angle}]: gathered 1 note(s)"],
    }


def curate_notes(state: ResearcherState) -> dict[str, Any]:
    ordered = sorted(state["raw_notes"], key=lambda n: n["angle"])
    return {"research_notes": ordered}


def build_researcher_subgraph() -> Any:
    sub = StateGraph(ResearcherState)
    sub.add_node("plan_angles", plan_angles)
    sub.add_node("gather_angle", gather_angle)
    sub.add_node("curate_notes", curate_notes)

    sub.add_edge(START, "plan_angles")
    sub.add_conditional_edges("plan_angles", fan_out_angles, ["gather_angle"])
    sub.add_edge("gather_angle", "curate_notes")
    sub.add_edge("curate_notes", END)
    return sub.compile()


RESEARCHER_GRAPH = build_researcher_subgraph()


def run_researcher(state: OrchestratorState) -> dict[str, Any]:
    """Wrapper translating between parent OrchestratorState and private ResearcherState."""
    sub_out = RESEARCHER_GRAPH.invoke(
        {
            "topic": state["topic"],
            "angles": [],
            "raw_notes": [],
            "research_notes": [],
            "handoff_log": [],
        }
    )
    return {
        "research_notes": sub_out["research_notes"],
        "handoff_log": sub_out["handoff_log"],
    }


# ---------- Analyst Subgraph ----------

def synthesize_analysis(state: OrchestratorState) -> dict[str, Any]:
    themes = [n["finding"] for n in state["research_notes"]]
    contradictions = [
        "Faster iteration from multi-agent specialization conflicts with higher per-run latency and token spend."
    ]
    return {
        "analysis": {
            "themes": themes,
            "contradictions": contradictions,
            "recommendation": "Use a deterministic supervisor with typed subgraphs for repeatable workflows.",
        },
        "handoff_log": [f"analyst: synthesized {len(themes)} themes and {len(contradictions)} contradiction"],
    }


def build_analyst_subgraph() -> Any:
    sub = StateGraph(OrchestratorState)
    sub.add_node("synthesize_analysis", synthesize_analysis)
    sub.add_edge(START, "synthesize_analysis")
    sub.add_edge("synthesize_analysis", END)
    return sub.compile()


# ---------- Writer Subgraph ----------

def draft_prose(state: OrchestratorState) -> dict[str, Any]:
    version = state["draft_version"] + 1
    analysis = state["analysis"]
    themes_md = "\n".join(f"- {t}" for t in analysis["themes"])
    risks_md = "\n".join(f"- {c}" for c in analysis["contradictions"])

    sections = [
        f"# Executive Brief: {state['topic']}",
        "## Executive Summary\nStructured stateful orchestration balances reliability with developer ergonomics.",
        f"## Key Findings & Trade-offs\n{themes_md}",
        f"## Contradictions & Risks\n{risks_md}",
    ]
    # Intentionally omit Recommendation on draft v1 to demonstrate critic-triggered revision.
    if version > 1 or "recommendation" not in state["critique"].get("feedback", "").lower():
        if version > 1:
            sections.append(f"## Recommendation\n{analysis['recommendation']}")

    return {
        "draft": "\n\n".join(sections),
        "draft_version": version,
        "handoff_log": [f"writer: produced draft v{version}"],
    }


def build_writer_subgraph() -> Any:
    sub = StateGraph(OrchestratorState)
    sub.add_node("draft_prose", draft_prose)
    sub.add_edge(START, "draft_prose")
    sub.add_edge("draft_prose", END)
    return sub.compile()


# ---------- Critic Subgraph ----------

def score_rubric(state: OrchestratorState) -> dict[str, Any]:
    draft = state["draft"]
    required_sections = ["## Executive Summary", "## Key Findings & Trade-offs", "## Recommendation"]
    missing = [sec for sec in required_sections if sec not in draft]
    score = round((len(required_sections) - len(missing)) / len(required_sections), 2)
    passed = len(missing) == 0
    feedback = "Meets all rubric sections." if passed else f"Missing required section(s): {', '.join(missing)}"
    next_rev = state["revision_count"] if passed else state["revision_count"] + 1

    return {
        "critique": {"passed": passed, "score": score, "feedback": feedback, "missing": missing},
        "critiqued_version": state["draft_version"],
        "revision_count": next_rev,
        "handoff_log": [
            f"critic: scored draft v{state['draft_version']} = {score:.2f} (passed={passed})"
        ],
    }


def build_critic_subgraph() -> Any:
    sub = StateGraph(OrchestratorState)
    sub.add_node("score_rubric", score_rubric)
    sub.add_edge(START, "score_rubric")
    sub.add_edge("score_rubric", END)
    return sub.compile()


# ---------- Supervisor & Finalize ----------

def supervisor(
    state: OrchestratorState,
) -> Command[Literal["researcher", "analyst", "writer", "critic", "finalize"]]:
    next_step = state["step_count"] + 1
    if next_step > state["max_steps"]:
        return Command(
            goto="finalize",
            update={"step_count": next_step, "handoff_log": [f"supervisor -> finalize (step_limit={state['max_steps']})"]},
        )

    if not state["research_notes"]:
        target: Literal["researcher", "analyst", "writer", "critic", "finalize"] = "researcher"
    elif not state["analysis"]:
        target = "analyst"
    elif state["draft_version"] == 0:
        target = "writer"
    elif state["draft_version"] > state["critiqued_version"]:
        target = "critic"
    elif not state["critique"].get("passed", False) and state["revision_count"] <= state["max_revisions"]:
        target = "writer"
    else:
        target = "finalize"

    return Command(
        goto=target,
        update={
            "step_count": next_step,
            "handoff_log": [f"supervisor -> {target} (step={next_step})"],
        },
    )


def finalize(state: OrchestratorState) -> dict[str, Any]:
    crit = state["critique"]
    footer = (
        f"\n\n---\nQuality Score: {crit.get('score', 0.0):.2f} | "
        f"Passed: {crit.get('passed', False)} | "
        f"Draft Version: v{state['draft_version']} | "
        f"Notes Used: {len(state['research_notes'])}"
    )
    return {"final_brief": state["draft"] + footer}


def build_multi_agent_graph() -> Any:
    builder = StateGraph(OrchestratorState)
    builder.add_node("supervisor", supervisor)
    builder.add_node("researcher", run_researcher)
    builder.add_node("analyst", build_analyst_subgraph())
    builder.add_node("writer", build_writer_subgraph())
    builder.add_node("critic", build_critic_subgraph())
    builder.add_node("finalize", finalize)

    builder.add_edge(START, "supervisor")
    for worker in ("researcher", "analyst", "writer", "critic"):
        builder.add_edge(worker, "supervisor")
    builder.add_edge("finalize", END)

    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    graph = build_multi_agent_graph()
    config = {"configurable": {"thread_id": "multi-agent-demo-001"}}
    initial: OrchestratorState = {
        "topic": "Evaluating LangGraph vs. Custom Orchestrators",
        "research_notes": [],
        "analysis": {},
        "draft": "",
        "draft_version": 0,
        "critique": {},
        "critiqued_version": 0,
        "revision_count": 0,
        "max_revisions": 2,
        "step_count": 0,
        "max_steps": 10,
        "final_brief": "",
        "handoff_log": [],
    }

    result = graph.invoke(initial, config=config)

    print("=== Multi-Agent Research Brief ===")
    print(result["final_brief"])
    print("\n=== Handoff Log ===")
    for line in result["handoff_log"]:
        print(" ", line)

    assert len(result["research_notes"]) == 3
    assert result["draft_version"] == 2
    assert result["critiqued_version"] == 2
    assert result["revision_count"] == 1
    assert result["critique"]["passed"] is True
    assert "## Recommendation" in result["final_brief"]
    assert result["step_count"] <= result["max_steps"]
    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()

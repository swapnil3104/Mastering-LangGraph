"""Lesson 10: Agent Design Patterns — Routing + Orchestrator-Worker (Send) + Evaluator.

Capstone example composing three production patterns inside one LangGraph >=1.0.0
`StateGraph`:
1. **Routing** (`Command`): sends simple queries straight to `fast_answer`.
2. **Orchestrator-Worker** (`Send` + `operator.add` fan-in): dynamically fans
   out parallel section writers capped by `MAX_WORKERS`.
3. **Evaluator**: verifies all required sections appear in the final output.

Runs completely offline with zero API keys or network access.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send


MAX_WORKERS = 4


# ---------------------------------------------------------------------------
# Parent and Worker state schemas
# ---------------------------------------------------------------------------
class ReportState(TypedDict):
    """Parent graph state combining routing, dynamic fan-in, and evaluation."""

    query: str
    topic: str
    route: str
    sections: list[str]
    completed_sections: Annotated[list[str], operator.add]
    final_report: str
    passed: bool


class WorkerInput(TypedDict):
    """Narrow state payload passed to each parallel worker via Send."""

    section: str
    topic: str


# ---------------------------------------------------------------------------
# Nodes: Router, Fast Path, Orchestrator, Worker, Synthesizer, Evaluator
# ---------------------------------------------------------------------------
def router_node(
    state: ReportState,
) -> Command[Literal["fast_answer", "orchestrator"]]:
    """Route trivial questions to a fast node and report requests to orchestrator."""
    q = state["query"].lower()
    if "report" in q or "launch" in q:
        return Command(update={"route": "complex"}, goto="orchestrator")
    return Command(update={"route": "fast"}, goto="fast_answer")


def fast_answer_node(state: ReportState) -> dict[str, Any]:
    """Low-latency direct answer path (0 parallel workers)."""
    return {
        "final_report": (
            "Quick answer: LangGraph builds stateful, cyclic AI workflows and agents."
        ),
        "passed": True,
    }


def orchestrator_node(state: ReportState) -> dict[str, Any]:
    """Dynamically determine subtasks, capped by MAX_WORKERS."""
    planned = ["executive_summary", "risks", "next_steps"]
    return {"sections": planned[:MAX_WORKERS]}


def dispatch_workers(state: ReportState) -> list[Send]:
    """Fan out one parallel `section_worker` invocation per planned section."""
    return [
        Send("section_worker", {"section": section, "topic": state["topic"]})
        for section in state["sections"]
    ]


def section_worker_node(payload: WorkerInput) -> dict[str, list[str]]:
    """Isolated worker writing one section of the report."""
    section = payload["section"]
    topic = payload["topic"]
    templates = {
        "executive_summary": f"Summary of {topic} launch readiness.",
        "risks": f"Top risk: peak-load latency monitoring for {topic}.",
        "next_steps": f"Next step: run canary rollout for {topic}.",
    }
    line = f"- [{section}] {templates.get(section, f'Details for {topic}.')}"
    return {"completed_sections": [line]}


def synthesizer_node(state: ReportState) -> dict[str, str]:
    """Fan-in step combining all worker outputs into one final report."""
    return {"final_report": "\n".join(state["completed_sections"])}


def evaluator_node(state: ReportState) -> dict[str, bool]:
    """Deterministic quality gate verifying every planned section is present."""
    report = state["final_report"]
    passed = all(f"[{section}]" in report for section in state["sections"])
    return {"passed": passed}


def build_capstone_graph() -> Any:
    """Compile the composed Routing + Orchestrator-Worker + Evaluator graph."""
    builder = StateGraph(ReportState)
    builder.add_node("router", router_node)
    builder.add_node("fast_answer", fast_answer_node)
    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("section_worker", section_worker_node)
    builder.add_node("synthesizer", synthesizer_node)
    builder.add_node("evaluator", evaluator_node)

    builder.add_edge(START, "router")
    # router routes via Command[Literal["fast_answer", "orchestrator"]].
    builder.add_edge("fast_answer", END)
    builder.add_conditional_edges("orchestrator", dispatch_workers, ["section_worker"])
    builder.add_edge("section_worker", "synthesizer")
    builder.add_edge("synthesizer", "evaluator")
    builder.add_edge("evaluator", END)
    return builder.compile()


def _base_state(query: str, topic: str) -> ReportState:
    return {
        "query": query,
        "topic": topic,
        "route": "",
        "sections": [],
        "completed_sections": [],
        "final_report": "",
        "passed": False,
    }


def main() -> None:
    """Exercise both the fast route and dynamic Send fan-out pipeline offline."""
    graph = build_capstone_graph()

    print("=== 1. Simple Query (Router -> fast_answer) ===")
    fast_res = graph.invoke(
        _base_state("What is LangGraph?", topic="langgraph"),
        config={"recursion_limit": 15},
    )
    print(
        f"Route: {fast_res['route']} | Workers run: {len(fast_res['completed_sections'])} "
        f"| Passed: {fast_res['passed']}"
    )
    print("Output:", fast_res["final_report"])
    assert fast_res["route"] == "fast"
    assert len(fast_res["completed_sections"]) == 0
    assert fast_res["passed"] is True

    print("\n=== 2. Complex Report (Router -> Orchestrator -> 3x Send -> Synthesizer -> Evaluator) ===")
    complex_res = graph.invoke(
        _base_state("Generate launch report for payments", topic="payments"),
        config={"recursion_limit": 15},
    )
    print(
        f"Route: {complex_res['route']} | Workers run: {len(complex_res['completed_sections'])} "
        f"| Passed: {complex_res['passed']}"
    )
    print("Report:\n" + complex_res["final_report"])
    assert complex_res["route"] == "complex"
    assert len(complex_res["completed_sections"]) == 3
    assert complex_res["passed"] is True
    for section in ("executive_summary", "risks", "next_steps"):
        assert f"[{section}]" in complex_res["final_report"]

    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()

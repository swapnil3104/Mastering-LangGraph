"""Five Canonical Workflow Design Patterns in LangGraph (v1.0+, offline, zero API keys).

Implements and verifies all 5 classic production workflow blueprints:
1. Prompt Chaining     (sequential chain + programmatic quality gate)
2. Routing             (classifier -> single specialist dispatch + fallback)
3. Parallelization     (static fan-out sectioning + pure reducer join)
4. Orchestrator-Worker (runtime planning + dynamic ``Send`` map-reduce)
5. Evaluator-Optimizer (bounded generate -> critique -> refine cycle)
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send


# ---------------------------------------------------------------------------
# 1. Prompt Chaining (Draft -> Quality Gate -> Polish)
# ---------------------------------------------------------------------------
class ChainState(TypedDict):
    topic: str
    draft: str
    gate_passed: bool
    output: str


def build_prompt_chaining_graph():
    def draft_node(state: ChainState) -> dict[str, str]:
        topic = state["topic"].strip()
        return {"draft": f"# {topic} — Concise intro and examples." if topic else ""}

    def gate_node(state: ChainState) -> dict[str, bool]:
        # Programmatic gate catches empty/short drafts before costly polish steps.
        return {"gate_passed": len(state["draft"]) >= 12}

    def route_gate(state: ChainState) -> Literal["polish", "abort"]:
        return "polish" if state["gate_passed"] else "abort"

    def polish_node(state: ChainState) -> dict[str, str]:
        return {"output": f"POLISHED: {state['draft']}"}

    def abort_node(state: ChainState) -> dict[str, str]:
        return {"output": "ABORTED: draft failed quality gate"}

    b = StateGraph(ChainState)
    b.add_node("draft", draft_node)
    b.add_node("gate", gate_node)
    b.add_node("polish", polish_node)
    b.add_node("abort", abort_node)
    b.add_edge(START, "draft")
    b.add_edge("draft", "gate")
    b.add_conditional_edges("gate", route_gate, {"polish": "polish", "abort": "abort"})
    b.add_edge("polish", END)
    b.add_edge("abort", END)
    return b.compile()


# ---------------------------------------------------------------------------
# 2. Routing (Classifier -> Specialist + Fallback)
# ---------------------------------------------------------------------------
class RouteState(TypedDict):
    query: str
    route: Literal["billing", "technical", "fallback"]
    queue: str


def build_routing_graph():
    def classify(state: RouteState) -> dict[str, str]:
        q = state["query"].lower()
        has_bill = any(k in q for k in ("invoice", "refund"))
        has_tech = any(k in q for k in ("timeout", "error", "api"))
        if has_bill and not has_tech:
            return {"route": "billing"}
        if has_tech and not has_bill:
            return {"route": "technical"}
        return {"route": "fallback"}

    def dispatch(state: RouteState) -> Literal["billing", "technical", "fallback"]:
        return state["route"]

    def billing(_: RouteState) -> dict[str, str]:
        return {"queue": "BILLING-OPS"}

    def technical(_: RouteState) -> dict[str, str]:
        return {"queue": "ENG-SUPPORT"}

    def fallback(_: RouteState) -> dict[str, str]:
        return {"queue": "GENERAL-TRIAGE"}

    b = StateGraph(RouteState)
    b.add_node("classify", classify)
    b.add_node("billing", billing)
    b.add_node("technical", technical)
    b.add_node("fallback", fallback)
    b.add_edge(START, "classify")
    b.add_conditional_edges(
        "classify",
        dispatch,
        {"billing": "billing", "technical": "technical", "fallback": "fallback"},
    )
    b.add_edge("billing", END)
    b.add_edge("technical", END)
    b.add_edge("fallback", END)
    return b.compile()


# ---------------------------------------------------------------------------
# 3. Parallelization (Sectioning via Static Fan-Out + Reducer Join)
# ---------------------------------------------------------------------------
def _merge_bool_dicts(left: dict[str, bool], right: dict[str, bool]) -> dict[str, bool]:
    return {**left, **right}


class ParallelState(TypedDict):
    text: str
    checks: Annotated[dict[str, bool], _merge_bool_dicts]
    score: str


def build_parallelization_graph():
    def check_clarity(state: ParallelState) -> dict[str, object]:
        return {"checks": {"clarity": "." in state["text"]}}

    def check_length(state: ParallelState) -> dict[str, object]:
        return {"checks": {"length": len(state["text"].split()) >= 4}}

    def check_policy(state: ParallelState) -> dict[str, object]:
        return {"checks": {"policy": "secret" not in state["text"].lower()}}

    def aggregate(state: ParallelState) -> dict[str, str]:
        passed = sum(1 for v in state["checks"].values() if v)
        return {"score": f"{passed}/{len(state['checks'])}"}

    b = StateGraph(ParallelState)
    b.add_node("check_clarity", check_clarity)
    b.add_node("check_length", check_length)
    b.add_node("check_policy", check_policy)
    b.add_node("aggregate", aggregate)

    workers = ["check_clarity", "check_length", "check_policy"]
    for w in workers:
        b.add_edge(START, w)
    b.add_edge(workers, "aggregate")
    b.add_edge("aggregate", END)
    return b.compile()


# ---------------------------------------------------------------------------
# 4. Orchestrator-Worker (Planner -> Dynamic Send -> Synthesizer)
# ---------------------------------------------------------------------------
class OrchState(TypedDict):
    subtopics: list[str]
    sections: Annotated[list[dict[str, str]], operator.add]
    report: str


class OrchWorkerState(TypedDict):
    topic: str


def build_orchestrator_worker_graph():
    def plan(state: OrchState) -> dict[str, object]:
        cleaned = sorted({t.strip().lower() for t in state["subtopics"] if t.strip()})
        return {"subtopics": cleaned}

    def fan_out(state: OrchState) -> list[Send] | str:
        if not state["subtopics"]:
            return "synthesize"
        return [Send("write_section", {"topic": t}) for t in state["subtopics"]]

    def write_section(state: OrchWorkerState) -> dict[str, list[dict[str, str]]]:
        t = state["topic"]
        return {"sections": [{"topic": t, "content": f"## {t.title()}\nKey notes on {t}."}]}

    def synthesize(state: OrchState) -> dict[str, str]:
        ordered = sorted(state["sections"], key=lambda s: s["topic"])
        report = "\n\n".join(s["content"] for s in ordered) if ordered else "Empty plan."
        return {"report": report}

    b = StateGraph(OrchState)
    b.add_node("plan", plan)
    b.add_node("write_section", write_section)
    b.add_node("synthesize", synthesize)
    b.add_edge(START, "plan")
    b.add_conditional_edges("plan", fan_out, ["write_section", "synthesize"])
    b.add_edge("write_section", "synthesize")
    b.add_edge("synthesize", END)
    return b.compile()


# ---------------------------------------------------------------------------
# 5. Evaluator-Optimizer (Bounded Generate -> Evaluate -> Refine Cycle)
# ---------------------------------------------------------------------------
class EvalOptState(TypedDict):
    draft: str
    attempts: int
    max_attempts: int
    passed: bool
    status: str


def build_evaluator_optimizer_graph():
    required_tags = ("# Title", "## Summary", "## Risks")

    def generate(state: EvalOptState) -> dict[str, object]:
        attempt = state["attempts"] + 1
        if attempt == 1:
            draft = "# Title"
        elif attempt == 2:
            draft = f"{state['draft']}\n## Summary\nOverview."
        else:
            draft = f"{state['draft']}\n## Risks\nLow."
        return {"draft": draft, "attempts": attempt}

    def evaluate(state: EvalOptState) -> dict[str, object]:
        passed = all(tag in state["draft"] for tag in required_tags)
        return {"passed": passed}

    def route_eval(state: EvalOptState) -> Literal["accept", "refine", "max_attempts"]:
        if state["passed"]:
            return "accept"
        if state["attempts"] >= state["max_attempts"]:
            return "max_attempts"
        return "refine"

    def finalize_ok(_: EvalOptState) -> dict[str, str]:
        return {"status": "PASSED"}

    def finalize_cap(_: EvalOptState) -> dict[str, str]:
        return {"status": "MAX_ATTEMPTS"}

    b = StateGraph(EvalOptState)
    b.add_node("generate", generate)
    b.add_node("evaluate", evaluate)
    b.add_node("finalize_ok", finalize_ok)
    b.add_node("finalize_cap", finalize_cap)
    b.add_edge(START, "generate")
    b.add_edge("generate", "evaluate")
    b.add_conditional_edges(
        "evaluate",
        route_eval,
        {"accept": "finalize_ok", "refine": "generate", "max_attempts": "finalize_cap"},
    )
    b.add_edge("finalize_ok", END)
    b.add_edge("finalize_cap", END)
    return b.compile()


if __name__ == "__main__":
    print("=== Five Canonical Workflow Design Patterns ===")

    # 1. Prompt Chaining
    p1 = build_prompt_chaining_graph().invoke(
        {"topic": "LangGraph Guide", "draft": "", "gate_passed": False, "output": ""}
    )
    print(f"  1. Prompt Chaining     -> passed={p1['gate_passed']} | output={p1['output']!r}")
    assert p1["gate_passed"] is True
    assert p1["output"].startswith("POLISHED:")

    # 2. Routing
    p2 = build_routing_graph().invoke({"query": "API request timeout error", "route": "fallback", "queue": ""})
    print(f"  2. Routing             -> route={p2['route']} | queue={p2['queue']}")
    assert p2["route"] == "technical"
    assert p2["queue"] == "ENG-SUPPORT"

    # 3. Parallelization
    p3 = build_parallelization_graph().invoke(
        {"text": "Clear documentation saves engineering time.", "checks": {}, "score": ""}
    )
    print(f"  3. Parallelization     -> score={p3['score']} | checks={sorted(p3['checks'].keys())}")
    assert p3["score"] == "3/3"

    # 4. Orchestrator-Worker
    p4 = build_orchestrator_worker_graph().invoke(
        {"subtopics": ["testing", "architecture", "deployment"], "sections": [], "report": ""}
    )
    topics4 = sorted(s["topic"] for s in p4["sections"])
    print(f"  4. Orchestrator-Worker -> sections={len(topics4)} | topics={topics4}")
    assert topics4 == ["architecture", "deployment", "testing"]

    # 5. Evaluator-Optimizer
    p5 = build_evaluator_optimizer_graph().invoke(
        {"draft": "", "attempts": 0, "max_attempts": 4, "passed": False, "status": ""},
        config={"recursion_limit": 15},
    )
    print(f"  5. Evaluator-Optimizer -> status={p5['status']} attempts={p5['attempts']}/{p5['max_attempts']}")
    assert p5["status"] == "PASSED"
    assert p5["attempts"] == 3

    print("\nAll 5 workflow pattern assertions passed.")

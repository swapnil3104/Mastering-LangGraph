"""Offline LangGraph interrupts deep-dive example (langgraph>=1.0.0).

Demonstrates:
1. Sequential multi-interrupt() calls in a single node (call-order matching + replay count).
2. Parallel fan-out interrupts across concurrent branches resumed via interrupt.id map.
3. Static compile-time breakpoint (interrupt_before) resumed with invoke(None, config).

No API keys or network access required.
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


# ---------------------------------------------------------------------------
# Part 1: Sequential multi-interrupt() calls in one node
# ---------------------------------------------------------------------------

SEQ_NODE_ENTRIES = 0


class DeployState(TypedDict):
    """State for sequential deployment confirmation."""

    env: str
    tag: str
    deployed: bool


def confirm_deploy(state: DeployState) -> dict:
    """Ask two sequential questions; LangGraph matches resume values by call order."""
    global SEQ_NODE_ENTRIES
    SEQ_NODE_ENTRIES += 1

    # Always keep sequential interrupt() calls in a stable, unconditional order.
    env = interrupt(
        {"step": 1, "prompt": "Choose deployment environment (staging/prod)."}
    )
    tag = interrupt({"step": 2, "prompt": f"Confirm release tag for {env}."})

    return {"env": str(env), "tag": str(tag), "deployed": True}


def build_sequential_graph():
    builder = StateGraph(DeployState)
    builder.add_node("confirm_deploy", confirm_deploy)
    builder.add_edge(START, "confirm_deploy")
    builder.add_edge("confirm_deploy", END)
    return builder.compile(checkpointer=InMemorySaver())


# ---------------------------------------------------------------------------
# Part 2: Parallel fan-out interrupts keyed by interrupt.id
# ---------------------------------------------------------------------------


class ReleaseState(TypedDict):
    """State for parallel legal + security sign-off."""

    version: str
    approvals: Annotated[list[str], operator.add]
    release_decision: str


def prepare_release(state: ReleaseState) -> dict:
    return {"approvals": []}


def legal_review(state: ReleaseState) -> dict:
    decision = interrupt({"team": "legal", "version": state["version"]})
    status = "approved" if decision.get("approved") else "rejected"
    return {"approvals": [f"legal:{status}"]}


def security_review(state: ReleaseState) -> dict:
    decision = interrupt({"team": "security", "version": state["version"]})
    status = "approved" if decision.get("approved") else "rejected"
    return {"approvals": [f"security:{status}"]}


def finalize_release(state: ReleaseState) -> dict:
    all_ok = all(item.endswith(":approved") for item in state["approvals"])
    return {"release_decision": "approved" if all_ok else "blocked"}


def build_parallel_graph():
    builder = StateGraph(ReleaseState)
    builder.add_node("prepare_release", prepare_release)
    builder.add_node("legal_review", legal_review)
    builder.add_node("security_review", security_review)
    builder.add_node("finalize_release", finalize_release)

    builder.add_edge(START, "prepare_release")
    # Parallel fan-out: both review nodes run in the same super-step.
    builder.add_edge("prepare_release", "legal_review")
    builder.add_edge("prepare_release", "security_review")
    # Fan-in: finalize waits for both branches to complete.
    builder.add_edge(["legal_review", "security_review"], "finalize_release")
    builder.add_edge("finalize_release", END)
    return builder.compile(checkpointer=InMemorySaver())


# ---------------------------------------------------------------------------
# Part 3: Static compile-time breakpoint (interrupt_before)
# ---------------------------------------------------------------------------


class NotifyState(TypedDict):
    """State for demonstrating interrupt_before static breakpoints."""

    message: str
    notified: bool


def draft_notice(state: NotifyState) -> dict:
    return {"message": f"[READY] {state['message']}"}


def notify(state: NotifyState) -> dict:
    return {"notified": True}


def build_static_breakpoint_graph():
    builder = StateGraph(NotifyState)
    builder.add_node("draft_notice", draft_notice)
    builder.add_node("notify", notify)
    builder.add_edge(START, "draft_notice")
    builder.add_edge("draft_notice", "notify")
    builder.add_edge("notify", END)
    return builder.compile(checkpointer=InMemorySaver(), interrupt_before=["notify"])


if __name__ == "__main__":
    print("=== Part 1: Sequential multi-interrupt (call-order matching) ===")
    seq_graph = build_sequential_graph()
    seq_cfg = {"configurable": {"thread_id": "seq-deploy-1"}}
    p1 = seq_graph.invoke({"env": "", "tag": "", "deployed": False}, seq_cfg)
    assert p1["__interrupt__"][0].value["step"] == 1
    print(f"Pause 1: {p1['__interrupt__'][0].value}")

    p2 = seq_graph.invoke(Command(resume="prod"), seq_cfg)
    assert p2["__interrupt__"][0].value["step"] == 2
    print(f"Pause 2: {p2['__interrupt__'][0].value}")

    seq_done = seq_graph.invoke(Command(resume="v2.4.0"), seq_cfg)
    assert seq_done["env"] == "prod"
    assert seq_done["tag"] == "v2.4.0"
    assert seq_done["deployed"] is True
    # Node entered 3 times: initial pause, pause 2, final resume.
    assert SEQ_NODE_ENTRIES == 3
    print(
        f"Completed sequential node | env={seq_done['env']} | "
        f"tag={seq_done['tag']} | node_entries={SEQ_NODE_ENTRIES}"
    )

    print("\n=== Part 2: Parallel fan-out interrupts (keyed by interrupt.id) ===")
    par_graph = build_parallel_graph()
    par_cfg = {"configurable": {"thread_id": "par-release-1"}}
    par_paused = par_graph.invoke(
        {"version": "2.4.0", "approvals": [], "release_decision": ""}, par_cfg
    )
    pending = par_graph.get_state(par_cfg).interrupts
    assert len(pending) == 2
    teams = sorted(intr.value["team"] for intr in pending)
    assert teams == ["legal", "security"]
    print(f"Pending parallel interrupts: {teams}")

    # Match each resume payload explicitly by interrupt.id (order-independent).
    resume_by_id = {
        intr.id: {"approved": True}
        for intr in pending
    }
    par_done = par_graph.invoke(Command(resume=resume_by_id), par_cfg)
    assert par_done["release_decision"] == "approved"
    assert sorted(par_done["approvals"]) == ["legal:approved", "security:approved"]
    print(
        f"Final release decision: {par_done['release_decision']} | "
        f"approvals={sorted(par_done['approvals'])}"
    )

    print("\n=== Part 3: Static breakpoint (interrupt_before) ===")
    static_graph = build_static_breakpoint_graph()
    st_cfg = {"configurable": {"thread_id": "static-1"}}
    static_graph.invoke({"message": "Maintenance tonight", "notified": False}, st_cfg)
    snap = static_graph.get_state(st_cfg)
    assert snap.next == ("notify",)
    print(f"Paused before: {snap.next}")

    st_done = static_graph.invoke(None, st_cfg)
    assert st_done["notified"] is True
    assert st_done["message"] == "[READY] Maintenance tonight"
    print(f"After invoke(None): notified={st_done['notified']}")

    print("\nAll interrupts assertions passed.")

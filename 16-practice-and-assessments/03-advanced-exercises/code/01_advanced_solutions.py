"""Reference solutions for Module 16 / 03 — Advanced Exercises.

Covers HITL interrupts, subgraph escalation (Command.PARENT), time-travel
forking, and runtime context injection (all offline, langgraph >= 1.0.0).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command, interrupt


# ---------------------------------------------------------------------------
# Drill 1: HITL Approval Gate (interrupt + Command(resume=...))
# ---------------------------------------------------------------------------
class DeployState(TypedDict):
    env: str
    approved: bool
    status: str


def prepare_deploy(state: DeployState) -> dict:
    return {"status": "awaiting_approval"}


def approval_gate(state: DeployState) -> dict:
    # Keep side effects OUT of nodes calling interrupt() because they replay on resume.
    decision = interrupt({"env": state["env"], "action": "deploy"})
    return {"approved": str(decision).lower() == "approve"}


def execute_deploy(state: DeployState) -> dict:
    if state["approved"]:
        return {"status": "deployed"}
    return {"status": "cancelled"}


def build_deploy_graph():
    builder = StateGraph(DeployState)
    builder.add_node("prepare", prepare_deploy)
    builder.add_node("approval_gate", approval_gate)
    builder.add_node("execute_deploy", execute_deploy)
    builder.add_edge(START, "prepare")
    builder.add_edge("prepare", "approval_gate")
    builder.add_edge("approval_gate", "execute_deploy")
    builder.add_edge("execute_deploy", END)
    return builder.compile(checkpointer=InMemorySaver())


# ---------------------------------------------------------------------------
# Drill 2: Subgraph with Parent Escalation (Command.PARENT)
# ---------------------------------------------------------------------------
class SupportState(TypedDict):
    query: str
    route: str
    resolved: bool


def triage_subnode(state: SupportState) -> Command[Literal["general_reply"]]:
    if "refund" in state["query"].lower():
        return Command(
            update={"route": "billing_specialist"},
            goto="billing_specialist",
            graph=Command.PARENT,
        )
    return Command(update={"route": "general_reply"}, goto="general_reply")


def general_reply(state: SupportState) -> dict:
    return {"resolved": True}


def billing_specialist(state: SupportState) -> dict:
    return {"resolved": True}


def build_support_graph():
    sub = StateGraph(SupportState)
    sub.add_node("triage", triage_subnode)
    sub.add_node("general_reply", general_reply)
    sub.add_edge(START, "triage")
    sub.add_edge("general_reply", END)
    compiled_sub = sub.compile()

    parent = StateGraph(SupportState)
    parent.add_node("intake_team", compiled_sub)
    parent.add_node("billing_specialist", billing_specialist)
    parent.add_edge(START, "intake_team")
    parent.add_edge("intake_team", END)
    parent.add_edge("billing_specialist", END)
    return parent.compile()


# ---------------------------------------------------------------------------
# Drill 3: Time-Travel Checkpoint Forking
# ---------------------------------------------------------------------------
class DraftState(TypedDict):
    draft: str
    final: str


def write_draft(state: DraftState) -> dict:
    return {"draft": state["draft"] or "draft-v1"}


def polish_draft(state: DraftState) -> dict:
    return {"final": f"FINAL: {state['draft']}"}


def build_draft_graph():
    builder = StateGraph(DraftState)
    builder.add_node("write_draft", write_draft)
    builder.add_node("polish_draft", polish_draft)
    builder.add_edge(START, "write_draft")
    builder.add_edge("write_draft", "polish_draft")
    builder.add_edge("polish_draft", END)
    return builder.compile(checkpointer=InMemorySaver())


# ---------------------------------------------------------------------------
# Drill 4: Runtime Context Injection (context_schema)
# ---------------------------------------------------------------------------
@dataclass
class TenantContext:
    tenant_id: str
    tier: str = "standard"


class GreetingState(TypedDict):
    text: str
    output: str


def format_greeting(state: GreetingState, runtime: Runtime[TenantContext]) -> dict:
    ctx = runtime.context
    return {"output": f"[{ctx.tier}:{ctx.tenant_id}] {state['text']}"}


def build_context_graph():
    builder = StateGraph(GreetingState, context_schema=TenantContext)
    builder.add_node("format", format_greeting)
    builder.add_edge(START, "format")
    builder.add_edge("format", END)
    return builder.compile()


def main() -> None:
    # Drill 1: HITL pause & resume
    deploy_app = build_deploy_graph()
    cfg = {"configurable": {"thread_id": f"deploy-{uuid.uuid4().hex}"}}
    paused = deploy_app.invoke({"env": "prod", "approved": False, "status": ""}, config=cfg)
    print("[Drill 1] Paused interrupts:", paused.get("__interrupt__"))
    resumed = deploy_app.invoke(Command(resume="approve"), config=cfg)
    assert resumed["status"] == "deployed"
    print("[Drill 1] Resumed result:", resumed)

    # Drill 2: Subgraph parent escalation
    support_app = build_support_graph()
    sup_res = support_app.invoke({"query": "I need a refund order", "route": "", "resolved": False})
    assert sup_res["route"] == "billing_specialist" and sup_res["resolved"]
    print("[Drill 2] Subgraph escalated cleanly to parent:", sup_res)

    # Drill 3: Time-travel fork
    draft_app = build_draft_graph()
    draft_cfg = {"configurable": {"thread_id": f"draft-{uuid.uuid4().hex}"}}
    orig = draft_app.invoke({"draft": "", "final": ""}, config=draft_cfg)
    history = list(draft_app.get_state_history(draft_cfg))
    after_write = next(snap for snap in history if snap.next == ("polish_draft",))
    fork_cfg = draft_app.update_state(after_write.config, {"draft": "draft-v2 (approved)"})
    forked = draft_app.invoke(None, config=fork_cfg)
    assert orig["final"] == "FINAL: draft-v1"
    assert forked["final"] == "FINAL: draft-v2 (approved)"
    print(f"[Drill 3] Original='{orig['draft']}' -> Forked='{forked['draft']}'")

    # Drill 4: context_schema runtime injection
    ctx_app = build_context_graph()
    ctx_res = ctx_app.invoke(
        {"text": "hi", "output": ""},
        context=TenantContext(tenant_id="alice", tier="pro"),
    )
    assert ctx_res["output"] == "[pro:alice] hi"
    print("[Drill 4] Context injected:", ctx_res)

    print("All advanced drills passed!")


if __name__ == "__main__":
    main()

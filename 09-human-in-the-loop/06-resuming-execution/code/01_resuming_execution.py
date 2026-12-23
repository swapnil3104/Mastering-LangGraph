"""Offline Resuming Execution example using langgraph>=1.0.0.

Demonstrates:
1. Cross-instance handoff (simulating a worker restart sharing a checkpointer).
2. Double-resume / stale ``interrupt_id`` guard via ``safe_resume()``.
3. Streaming updates across interrupt and resume boundaries (``stream_mode="updates"``).
4. Static breakpoint recovery (``invoke(None, config)``) and historical checkpoint replay.

No API keys or network access required.
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class JobState(TypedDict):
    """State for a resumable background approval job."""

    job_id: str
    action: str
    approved: bool
    executed: bool
    audit_log: Annotated[list[str], operator.add]


def prepare(state: JobState) -> dict:
    return {"audit_log": [f"prepared {state['job_id']}: {state['action']}"]}


def review(state: JobState) -> dict:
    decision = interrupt(
        {
            "job_id": state["job_id"],
            "action": state["action"],
            "prompt": "Confirm execution of this job.",
        }
    )
    approved = bool(decision.get("approved", False))
    return {
        "approved": approved,
        "audit_log": [f"reviewed {state['job_id']}: approved={approved}"],
    }


def execute(state: JobState) -> dict:
    if not state["approved"]:
        return {"executed": False, "audit_log": [f"skipped {state['job_id']}"]}
    return {"executed": True, "audit_log": [f"executed {state['job_id']}"]}


def build_job_graph(checkpointer: InMemorySaver, interrupt_before: list[str] | None = None):
    """Inject checkpointer externally so multiple graph instances can share state."""
    builder = StateGraph(JobState)
    builder.add_node("prepare", prepare)
    builder.add_node("review", review)
    builder.add_node("execute", execute)

    builder.add_edge(START, "prepare")
    builder.add_edge("prepare", "review")
    builder.add_edge("review", "execute")
    builder.add_edge("execute", END)

    return builder.compile(
        checkpointer=checkpointer,
        interrupt_before=interrupt_before or [],
    )


def safe_resume(
    graph,
    thread_id: str,
    expected_interrupt_id: str,
    decision: dict,
) -> dict:
    """Resume safely while guarding against missing threads, duplicates, and stale IDs."""
    config = {"configurable": {"thread_id": thread_id}}
    snap = graph.get_state(config)

    if not snap.values and not snap.next:
        raise KeyError(f"Unknown thread_id: {thread_id!r}")

    if not snap.interrupts:
        if not snap.next:
            # Already completed: return idempotent status instead of re-running.
            return {"status": "already_completed", "values": snap.values}
        raise RuntimeError(
            f"Thread {thread_id!r} is paused without a dynamic interrupt (next={snap.next})."
        )

    pending_ids = {intr.id for intr in snap.interrupts}
    if expected_interrupt_id not in pending_ids:
        raise ValueError(
            f"Stale interrupt_id {expected_interrupt_id!r}; pending={sorted(pending_ids)}"
        )

    result = graph.invoke(Command(resume=decision), config)
    return {"status": "completed", "values": result}


def make_job(job_id: str, action: str) -> JobState:
    return {
        "job_id": job_id,
        "action": action,
        "approved": False,
        "executed": False,
        "audit_log": [],
    }


if __name__ == "__main__":
    # Shared checkpointer represents durable storage (e.g., PostgresSaver in production).
    shared_checkpointer = InMemorySaver()

    print("=== Part 1: Cross-instance handoff (simulated restart) ===")
    worker_a = build_job_graph(shared_checkpointer)
    tid = "handoff-1"
    cfg = {"configurable": {"thread_id": tid}}
    paused = worker_a.invoke(make_job("JOB-1", "Rotate API keys"), cfg)
    assert "__interrupt__" in paused
    intr_id = paused["__interrupt__"][0].id
    print(f"Worker A paused | thread_id={tid} | interrupt_id={intr_id}")

    # Discard worker_a and build a brand-new worker_b connected to the same checkpointer.
    del worker_a
    worker_b = build_job_graph(shared_checkpointer)
    resumed = safe_resume(worker_b, tid, intr_id, {"approved": True})
    assert resumed["status"] == "completed"
    assert resumed["values"]["executed"] is True
    print(
        f"Worker B resumed via safe_resume | status={resumed['status']} | "
        f"executed={resumed['values']['executed']}"
    )

    # Duplicate webhook delivery must be handled idempotently.
    dup = safe_resume(worker_b, tid, intr_id, {"approved": True})
    assert dup["status"] == "already_completed"
    assert dup["values"]["audit_log"].count("executed JOB-1") == 1
    print(f"Worker B duplicate resume check | status={dup['status']}")

    print("\n=== Part 2: Streaming updates across pause and resume ===")
    stream_cp = InMemorySaver()
    stream_graph = build_job_graph(stream_cp)
    scfg = {"configurable": {"thread_id": "stream-1"}}

    initial_events: list[str] = []
    for chunk in stream_graph.stream(
        make_job("JOB-2", "Clear cache"), scfg, stream_mode="updates"
    ):
        initial_events.extend(chunk.keys())
    assert "prepare" in initial_events
    assert "__interrupt__" in initial_events
    print(f"Initial stream events: {initial_events}")

    resume_events: list[str] = []
    for chunk in stream_graph.stream(
        Command(resume={"approved": True}), scfg, stream_mode="updates"
    ):
        resume_events.extend(chunk.keys())
    assert resume_events == ["review", "execute"]
    print(f"Resume stream events: {resume_events}")

    print("\n=== Part 3: Static breakpoint recovery & historical replay ===")
    bp_cp = InMemorySaver()
    bp_graph = build_job_graph(bp_cp, interrupt_before=["execute"])
    bcfg = {"configurable": {"thread_id": "bp-1"}}

    # First run pauses at dynamic review interrupt.
    bp_graph.invoke(make_job("JOB-3", "Deploy patch"), bcfg)
    # Resume dynamic review -> graph now pauses at static breakpoint before 'execute'.
    bp_graph.invoke(Command(resume={"approved": True}), bcfg)
    bp_snap = bp_graph.get_state(bcfg)
    assert bp_snap.next == ("execute",)
    assert bp_snap.interrupts == ()
    print(f"Paused at static breakpoint: {bp_snap.next}")

    # Resume static breakpoint with None (same mechanism used for crash recovery).
    bp_done = bp_graph.invoke(None, bcfg)
    assert bp_done["executed"] is True
    print(f"After invoke(None): executed={bp_done['executed']}")

    # Replay from the historical checkpoint right before 'execute'.
    replay_snap = next(
        s for s in bp_graph.get_state_history(bcfg) if s.next == ("execute",)
    )
    replayed = bp_graph.invoke(None, replay_snap.config)
    assert replayed["executed"] is True
    print(f"Replayed from historical checkpoint: {replay_snap.next} -> executed={replayed['executed']}")

    print("\nAll resuming execution assertions passed.")

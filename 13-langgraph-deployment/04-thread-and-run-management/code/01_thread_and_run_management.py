"""Offline orchestrator modeling LangGraph Threads, Checkpoints, Runs, and Crons.

Runs completely offline using only the Python standard library (zero network
calls, API keys, Docker daemon, or `langgraph` installation required).
Models:
- Thread lifecycle (`idle`, `busy`, `interrupted`, `error`)
- All 4 `multitask_strategy` modes (`reject`, `enqueue`, `interrupt`, `rollback`)
- Checkpoint history, `update_state()` time-travel forking, and HITL resume
- 5-field cron expression validation
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
import re
from typing import Any

VALID_STRATEGIES = frozenset({"reject", "enqueue", "interrupt", "rollback"})
CRON_FIELD_RE = re.compile(r"^(\*|\d+(-\d+)?)(/\d+)?(,(\*|\d+(-\d+)?)(/\d+)?)*$")


class ConflictError(RuntimeError):
    """Raised when `multitask_strategy='reject'` encounters an active run."""


@dataclass(frozen=True)
class Checkpoint:
    """Immutable checkpoint snapshot persisted after a superstep or fork."""

    checkpoint_id: str
    parent_id: str | None
    run_id: str | None
    node: str
    values: dict[str, Any]
    next_nodes: tuple[str, ...] = ()
    interrupt_payload: dict[str, Any] | None = None


@dataclass
class Run:
    """Tracked execution targeting a thread."""

    run_id: str
    thread_id: str
    payload: dict[str, Any]
    status: str = "pending"  # pending | running | success | interrupted | rolled_back
    pre_run_checkpoint_id: str | None = None


@dataclass
class Thread:
    """Thread record holding ordered checkpoints, active run, and FIFO queue."""

    thread_id: str
    status: str = "idle"
    checkpoints: list[Checkpoint] = field(default_factory=list)
    active_run: Run | None = None
    queue: list[Run] = field(default_factory=list)


def validate_cron_expression(expr: str) -> tuple[str, ...]:
    """Validate a standard 5-field UTC cron expression (`min hour dom mon dow`)."""
    parts = expr.strip().split()
    if len(parts) != 5:
        raise ValueError(f"Cron expression must have 5 fields (min hour dom mon dow), got {expr!r}")
    for idx, part in enumerate(parts):
        if not CRON_FIELD_RE.match(part):
            raise ValueError(f"Invalid cron syntax in field {idx}: {part!r}")
    return tuple(parts)


class MockThreadRunOrchestrator:
    """In-memory subset of LangGraph Server's thread, run, and cron manager."""

    def __init__(self) -> None:
        self._threads: dict[str, Thread] = {}
        self._crons: dict[str, dict[str, Any]] = {}
        self._seq = 0

    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}-{self._seq:04d}"

    def create_thread(self, thread_id: str | None = None) -> Thread:
        tid = thread_id or self._next_id("thr")
        if tid in self._threads:
            raise ConflictError(f"Thread {tid!r} already exists")
        root = Checkpoint(
            checkpoint_id=self._next_id("cp"),
            parent_id=None,
            run_id=None,
            node="__start__",
            values={"messages": []},
        )
        thread = Thread(thread_id=tid, status="idle", checkpoints=[root])
        self._threads[tid] = thread
        return thread

    def get_state(self, thread_id: str) -> Checkpoint:
        return self._threads[thread_id].checkpoints[-1]

    def get_history(self, thread_id: str) -> list[Checkpoint]:
        return list(reversed(self._threads[thread_id].checkpoints))

    def submit_run(
        self,
        thread_id: str,
        payload: dict[str, Any],
        *,
        multitask_strategy: str = "reject",
        start_immediately: bool = True,
    ) -> Run:
        if multitask_strategy not in VALID_STRATEGIES:
            raise ValueError(f"Invalid multitask_strategy: {multitask_strategy!r}")
        thread = self._threads[thread_id]
        run = Run(run_id=self._next_id("run"), thread_id=thread_id, payload=deepcopy(payload))

        if thread.active_run is not None:
            if multitask_strategy == "reject":
                raise ConflictError(
                    f"Thread {thread_id!r} already has active run {thread.active_run.run_id!r}"
                )
            if multitask_strategy == "enqueue":
                thread.queue.append(run)
                return run
            if multitask_strategy == "interrupt":
                # Keep partial checkpoints written by the interrupted run.
                thread.active_run.status = "interrupted"
                thread.active_run = None
            elif multitask_strategy == "rollback":
                # Remove checkpoints created during the superseded active run.
                superseded = thread.active_run
                thread.checkpoints = [cp for cp in thread.checkpoints if cp.run_id != superseded.run_id]
                superseded.status = "rolled_back"
                thread.active_run = None

        run.pre_run_checkpoint_id = thread.checkpoints[-1].checkpoint_id
        if start_immediately:
            run.status = "running"
            thread.active_run = run
            thread.status = "busy"
        return run

    def write_step(
        self,
        thread_id: str,
        run_id: str,
        node: str,
        delta: dict[str, Any],
        *,
        interrupt_payload: dict[str, Any] | None = None,
    ) -> Checkpoint:
        thread = self._threads[thread_id]
        if thread.active_run is None or thread.active_run.run_id != run_id:
            raise RuntimeError(f"Run {run_id!r} is not active on thread {thread_id!r}")
        latest = thread.checkpoints[-1]
        new_values = deepcopy(latest.values)
        if "messages" in delta:
            new_values["messages"].extend(delta["messages"])
        for k, v in delta.items():
            if k != "messages":
                new_values[k] = v

        cp = Checkpoint(
            checkpoint_id=self._next_id("cp"),
            parent_id=latest.checkpoint_id,
            run_id=run_id,
            node=node,
            values=new_values,
            next_nodes=(node,) if interrupt_payload else (),
            interrupt_payload=interrupt_payload,
        )
        thread.checkpoints.append(cp)
        if interrupt_payload is not None:
            thread.active_run.status = "interrupted"
            thread.active_run = None
            thread.status = "interrupted"
        return cp

    def complete_run(self, thread_id: str, run_id: str) -> Run | None:
        thread = self._threads[thread_id]
        assert thread.active_run is not None and thread.active_run.run_id == run_id
        thread.active_run.status = "success"
        thread.active_run = None
        if thread.queue:
            nxt = thread.queue.pop(0)
            nxt.pre_run_checkpoint_id = thread.checkpoints[-1].checkpoint_id
            nxt.status = "running"
            thread.active_run = nxt
            thread.status = "busy"
            return nxt
        thread.status = "idle"
        return None

    def resume_interrupt(self, thread_id: str, resume_value: Any) -> Checkpoint:
        thread = self._threads[thread_id]
        if thread.status != "interrupted":
            raise RuntimeError(f"Thread {thread_id!r} is not interrupted (status={thread.status})")
        run = self.submit_run(thread_id, {"command": {"resume": resume_value}})
        cp = self.write_step(thread_id, run.run_id, "approval_gate", {"approval": resume_value})
        self.complete_run(thread_id, run.run_id)
        return cp

    def fork_state(self, thread_id: str, checkpoint_id: str, values: dict[str, Any], as_node: str) -> Checkpoint:
        thread = self._threads[thread_id]
        base = next(cp for cp in thread.checkpoints if cp.checkpoint_id == checkpoint_id)
        merged = deepcopy(base.values)
        merged.update(values)
        forked = Checkpoint(
            checkpoint_id=self._next_id("cp"),
            parent_id=base.checkpoint_id,
            run_id=None,
            node=as_node,
            values=merged,
        )
        thread.checkpoints.append(forked)
        return forked

    def create_cron(self, assistant_id: str, schedule: str, payload: dict[str, Any]) -> dict[str, Any]:
        fields = validate_cron_expression(schedule)
        cron_id = self._next_id("cron")
        record = {
            "cron_id": cron_id,
            "assistant_id": assistant_id,
            "schedule": schedule,
            "fields": fields,
            "payload": payload,
        }
        self._crons[cron_id] = record
        return record


def _run_demo() -> None:
    orch = MockThreadRunOrchestrator()

    # 1. reject vs enqueue
    t1 = orch.create_thread("thr-chat").thread_id
    r1 = orch.submit_run(t1, {"text": "first"})
    try:
        orch.submit_run(t1, {"text": "too fast"}, multitask_strategy="reject")
    except ConflictError:
        pass
    else:
        raise AssertionError("Expected ConflictError for multitask_strategy='reject'")

    r2 = orch.submit_run(t1, {"text": "queued"}, multitask_strategy="enqueue")
    assert r2.status == "pending"
    orch.write_step(t1, r1.run_id, "agent", {"messages": ["msg-1"]})
    promoted = orch.complete_run(t1, r1.run_id)
    assert promoted is not None and promoted.run_id == r2.run_id and promoted.status == "running"
    orch.complete_run(t1, r2.run_id)
    assert orch.get_state(t1).values["messages"] == ["msg-1"]

    # 2. interrupt preserves partial checkpoint
    t2 = orch.create_thread("thr-interrupt").thread_id
    ra = orch.submit_run(t2, {"text": "draft A"})
    orch.write_step(t2, ra.run_id, "agent", {"messages": ["partial-A"]})
    rb = orch.submit_run(t2, {"text": "redirect B"}, multitask_strategy="interrupt")
    assert ra.status == "interrupted"
    assert orch.get_state(t2).values["messages"] == ["partial-A"]
    orch.write_step(t2, rb.run_id, "agent", {"messages": ["final-B"]})
    orch.complete_run(t2, rb.run_id)
    assert orch.get_state(t2).values["messages"] == ["partial-A", "final-B"]

    # 3. rollback removes partial checkpoints of superseded run
    t3 = orch.create_thread("thr-rollback").thread_id
    rc = orch.submit_run(t3, {"text": "typo"})
    orch.write_step(t3, rc.run_id, "agent", {"messages": ["bad-partial"]})
    rd = orch.submit_run(t3, {"text": "corrected"}, multitask_strategy="rollback")
    assert rc.status == "rolled_back"
    assert orch.get_state(t3).values["messages"] == []
    orch.write_step(t3, rd.run_id, "agent", {"messages": ["clean-reply"]})
    orch.complete_run(t3, rd.run_id)
    assert orch.get_state(t3).values["messages"] == ["clean-reply"]

    # 4. HITL interrupt() + resume + time-travel fork
    t4 = orch.create_thread("thr-hitl").thread_id
    r_hitl = orch.submit_run(t4, {"text": "refund $200"})
    cp_paused = orch.write_step(
        t4,
        r_hitl.run_id,
        "approval_gate",
        {"requested_amount": 200},
        interrupt_payload={"question": "Approve $200 refund?"},
    )
    assert orch._threads[t4].status == "interrupted"
    cp_resumed = orch.resume_interrupt(t4, {"approved": True})
    assert cp_resumed.values["approval"] == {"approved": True}
    assert orch._threads[t4].status == "idle"

    forked = orch.fork_state(t4, cp_paused.checkpoint_id, {"requested_amount": 100}, as_node="approval_gate")
    assert forked.parent_id == cp_paused.checkpoint_id
    assert forked.values["requested_amount"] == 100
    assert len(orch.get_history(t4)) == 4  # root + paused + resumed + forked

    # 5. Cron validation
    cron = orch.create_cron("ops_digest", "0 8 * * 1-5", {"task": "daily_summary"})
    assert cron["fields"] == ("0", "8", "*", "*", "1-5")
    try:
        validate_cron_expression("0 8 * *")
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError for 4-field cron expression")

    print("Thread histories verified:")
    print(f"  interrupt thread messages : {orch.get_state(t2).values['messages']}")
    print(f"  rollback thread messages  : {orch.get_state(t3).values['messages']}")
    print(f"  HITL forked parent/amount : {forked.parent_id} / {forked.values['requested_amount']}")
    print(f"  Scheduled cron            : {cron['cron_id']} ({cron['schedule']})")
    print("All assertions passed!")


if __name__ == "__main__":
    _run_demo()

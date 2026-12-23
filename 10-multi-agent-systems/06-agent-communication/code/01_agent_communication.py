"""Runnable offline Agent Communication example (langgraph >= 1.0.0).

Demonstrates clean, typed inter-agent communication and context isolation:
    1. input_schema / output_schema hiding private scratchpads from callers.
    2. Pure, idempotent merge_envelopes reducer deduplicating by msg_id.
    3. Role-based inbox filtering keeping visibility="internal" hidden from writer.
    4. Immutable context_schema injected via langgraph.runtime.Runtime.

Zero API keys or network calls are required.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime


class MessageEnvelope(TypedDict):
    """Structured message passed between specialist agents."""

    msg_id: str
    sender: str
    recipient: str
    kind: Literal["facts", "metrics", "draft", "audit"]
    visibility: Literal["shared", "internal"]
    payload: str


def merge_envelopes(
    existing: list[MessageEnvelope],
    incoming: list[MessageEnvelope],
) -> list[MessageEnvelope]:
    """Pure, order-preserving deduplicating reducer keyed by msg_id."""
    seen = {env["msg_id"] for env in existing}
    merged = list(existing)
    for env in incoming:
        if env["msg_id"] not in seen:
            merged.append(env)
            seen.add(env["msg_id"])
    return merged


def select_inbox(
    envelopes: list[MessageEnvelope],
    agent_name: str,
    allow_internal: bool = False,
) -> list[MessageEnvelope]:
    """Return only envelopes targeting agent_name (or 'all') matching visibility."""
    return [
        env
        for env in envelopes
        if env["recipient"] in (agent_name, "all")
        and (allow_internal or env["visibility"] == "shared")
    ]


@dataclass(frozen=True)
class AppContext:
    """Immutable runtime metadata excluded from persisted checkpoints."""

    tenant_id: str


class PublicInput(TypedDict):
    """External graph input contract."""

    query: str


class PublicOutput(TypedDict):
    """External graph output contract (hides internal keys)."""

    final_response: str


class CommState(TypedDict):
    """Full internal state visible only inside the graph."""

    query: str
    final_response: str
    raw_scratchpad: str
    envelopes: Annotated[list[MessageEnvelope], merge_envelopes]


def extractor_node(state: CommState) -> dict[str, object]:
    """Extracts facts and emits both a shared envelope and an internal audit note."""
    # Private raw text stays hidden inside raw_scratchpad and never goes to writer.
    raw = f"RAW_DUMP for {state['query']}: noisy log line 1; retention=96%; 2 flagged accounts."
    shared_fact: MessageEnvelope = {
        "msg_id": "env-facts-1",
        "sender": "extractor",
        "recipient": "analyst",
        "kind": "facts",
        "visibility": "shared",
        "payload": "Enterprise retention at 96%; 2 accounts flagged for follow-up.",
    }
    writer_fact: MessageEnvelope = {
        "msg_id": "env-facts-writer-1",
        "sender": "extractor",
        "recipient": "writer",
        "kind": "facts",
        "visibility": "shared",
        "payload": "Enterprise retention at 96%; 2 accounts flagged for follow-up.",
    }
    internal_alert: MessageEnvelope = {
        "msg_id": "env-audit-secret-1",
        "sender": "extractor",
        "recipient": "writer",
        "kind": "audit",
        "visibility": "internal",  # MUST NOT be visible to writer!
        "payload": "INTERNAL_SECRET: Margin dip pending CFO review.",
    }
    return {
        "raw_scratchpad": raw,
        # Intentionally include a duplicate msg_id to prove reducer idempotency.
        "envelopes": [shared_fact, shared_fact, writer_fact, internal_alert],
    }


def analyst_node(state: CommState) -> dict[str, object]:
    """Reads only analyst's filtered inbox and publishes metrics for writer."""
    inbox = select_inbox(state["envelopes"], agent_name="analyst", allow_internal=False)
    assert len(inbox) == 1 and inbox[0]["kind"] == "facts"
    metrics: MessageEnvelope = {
        "msg_id": "env-metrics-1",
        "sender": "analyst",
        "recipient": "writer",
        "kind": "metrics",
        "visibility": "shared",
        "payload": "ARR expansion +$180k projected.",
    }
    return {"envelopes": [metrics]}


def writer_node(
    state: CommState,
    runtime: Runtime[AppContext],
) -> dict[str, object]:
    """Reads filtered shared inbox only and formats output using runtime context."""
    inbox = select_inbox(state["envelopes"], agent_name="writer", allow_internal=False)
    assert all(env["visibility"] == "shared" for env in inbox)
    assert all("INTERNAL_SECRET" not in env["payload"] for env in inbox)

    facts = next(env["payload"] for env in inbox if env["kind"] == "facts")
    metrics = next(env["payload"] for env in inbox if env["kind"] == "metrics")
    tenant = runtime.context.tenant_id

    response = (
        f"[Tenant: {tenant}] Summary for '{state['query']}':\n"
        f"Key facts: {facts}\n"
        f"Metrics: {metrics}"
    )
    return {"final_response": response}


def build_comm_graph():
    builder = StateGraph(
        CommState,
        input_schema=PublicInput,
        output_schema=PublicOutput,
        context_schema=AppContext,
    )
    builder.add_node("extractor", extractor_node)
    builder.add_node("analyst", analyst_node)
    builder.add_node("writer", writer_node)

    builder.add_edge(START, "extractor")
    builder.add_edge("extractor", "analyst")
    builder.add_edge("analyst", "writer")
    builder.add_edge("writer", END)
    return builder.compile()


def main() -> None:
    """Validate schema hiding, dedup reducer, visibility filtering, and context."""
    # Standalone reducer idempotency unit test.
    sample: MessageEnvelope = {
        "msg_id": "x1",
        "sender": "a",
        "recipient": "b",
        "kind": "facts",
        "visibility": "shared",
        "payload": "hello",
    }
    assert len(merge_envelopes([sample], [sample])) == 1

    graph = build_comm_graph()
    result = graph.invoke(
        {"query": "Q4 renewal outlook"},
        context=AppContext(tenant_id="acme-corp"),
    )

    assert list(result.keys()) == ["final_response"]
    assert "raw_scratchpad" not in result
    assert "envelopes" not in result
    assert "INTERNAL_SECRET" not in result["final_response"]
    assert "[Tenant: acme-corp]" in result["final_response"]
    assert "ARR expansion +$180k" in result["final_response"]

    print("=== Agent Communication Demo (Offline) ===")
    print("Public output keys:", list(result.keys()))
    print("Internal keys exposed to caller? False")
    print("Writer saw internal audit alert? False")
    print("Dedup reducer check: duplicate msg_id collapsed cleanly")
    print("\nFinal Response:\n" + result["final_response"])
    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()

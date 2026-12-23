"""Offline demonstration of LangGraph (>=1.0.0) runtime context injection.

Covers:
1. Defining a frozen context_schema dataclass (replaces deprecated config_schema).
2. Accessing runtime.context, runtime.store, and runtime.stream_writer in nodes.
3. Enforcing multi-tenant isolation on a single compiled graph instance.
4. Keeping non-checkpointed policies/dependencies out of saved graph state.

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore


@dataclass(frozen=True)
class TenantContext:
    """Immutable per-invocation dependency and policy object."""

    tenant_id: str
    tier: str
    max_results: int


class PolicyState(TypedDict):
    """Minimal checkpointed workflow state (no secrets or tenant config stored)."""

    query: str
    tone: str
    allowed_features: list[str]
    summary: str


def load_preferences(state: PolicyState, runtime: Runtime[TenantContext]) -> dict[str, object]:
    """Read tenant-scoped preferences from runtime.store without polluting state."""
    del state
    ctx = runtime.context
    assert runtime.store is not None, "Expected compiled graph to attach a BaseStore"

    record = runtime.store.get(("tenant_prefs", ctx.tenant_id), "profile")
    tone = record.value["tone"] if record is not None else "brief"
    runtime.stream_writer({"event": "prefs_loaded", "tenant": ctx.tenant_id, "tier": ctx.tier})
    return {"tone": tone}


def apply_policy(state: PolicyState, runtime: Runtime[TenantContext]) -> dict[str, object]:
    """Compute tier-gated features strictly from immutable runtime.context."""
    ctx = runtime.context
    features = ["basic"]
    if ctx.tier == "enterprise":
        features.extend(["audit", "sso"])

    runtime.stream_writer({"event": "policy_applied", "limit": ctx.max_results})
    summary = (
        f"[{ctx.tenant_id}] tone={state['tone']} | "
        f"limit={ctx.max_results} | features={features}"
    )
    return {"allowed_features": features, "summary": summary}


def build_policy_graph():
    """Compile a reusable multi-tenant graph using context_schema + InMemoryStore."""
    store = InMemoryStore()
    store.put(("tenant_prefs", "globex-ent"), "profile", {"tone": "detailed"})

    builder = StateGraph(PolicyState, context_schema=TenantContext)
    builder.add_node("load_preferences", load_preferences)
    builder.add_node("apply_policy", apply_policy)
    builder.add_edge(START, "load_preferences")
    builder.add_edge("load_preferences", "apply_policy")
    builder.add_edge("apply_policy", END)

    return builder.compile(checkpointer=InMemorySaver(), store=store)


def main() -> None:
    """Run two isolated tenant invocations on the same compiled graph."""
    graph = build_policy_graph()

    print("=== 1. Free Tenant Run ===")
    free_ctx = TenantContext(tenant_id="acme-free", tier="free", max_results=2)
    free_cfg = {"configurable": {"thread_id": "thread-free"}}
    free_res = graph.invoke(
        {"query": "status", "tone": "", "allowed_features": [], "summary": ""},
        config=free_cfg,
        context=free_ctx,
    )
    print(f"Result: {free_res['summary']}")
    assert free_res["tone"] == "brief"
    assert free_res["allowed_features"] == ["basic"]

    print("\n=== 2. Enterprise Tenant Run (with Custom Stream Events) ===")
    ent_ctx = TenantContext(tenant_id="globex-ent", tier="enterprise", max_results=10)
    ent_cfg = {"configurable": {"thread_id": "thread-ent"}}
    custom_events: list[dict[str, object]] = []
    final_update: dict[str, object] = {}

    for mode, chunk in graph.stream(
        {"query": "status", "tone": "", "allowed_features": [], "summary": ""},
        config=ent_cfg,
        context=ent_ctx,
        stream_mode=["updates", "custom"],
    ):
        if mode == "custom":
            custom_events.append(chunk)
        elif mode == "updates":
            for node_update in chunk.values():
                final_update.update(node_update)

    print(f"Custom events: {custom_events}")
    print(f"Result: {final_update['summary']}")
    assert final_update["tone"] == "detailed"
    assert final_update["allowed_features"] == ["basic", "audit", "sso"]
    assert len(custom_events) == 2
    assert custom_events[0]["tenant"] == "globex-ent"

    # Confirm runtime context keys never leak into saved checkpoint values.
    saved_keys = set(graph.get_state(ent_cfg).values.keys())
    assert "tenant_id" not in saved_keys
    assert "max_results" not in saved_keys

    print("All runtime context assertions passed.")


if __name__ == "__main__":
    main()

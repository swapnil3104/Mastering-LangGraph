"""Offline demonstration of context management in LangGraph (>=1.0.0).

Covers:
1. Separating compactable working_messages from an append-only audit_log.
2. Token-budget estimation with atomic turn/tool-pair grouping (never orphans tool results).
3. Rolling summarization triggered above a high-water mark threshold.
4. Atomically shrinking working_messages via Overwrite(...) from langgraph.types.

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Overwrite


class ContextState(TypedDict):
    """State tracking bounded working context alongside full audit history."""

    system_prompt: str
    summary: str
    incoming_messages: list[dict[str, str]]
    working_messages: Annotated[list[dict[str, str]], operator.add]
    audit_log: Annotated[list[dict[str, str]], operator.add]
    token_budget: int
    compact_threshold: int
    prompt_view: list[dict[str, str]]


def estimate_tokens(messages: list[dict[str, str]]) -> int:
    """Fast deterministic token approximation (~4 chars per token + framing overhead)."""
    return sum((len(msg["content"]) + 3) // 4 + 3 for msg in messages)


def group_atomic_units(messages: list[dict[str, str]]) -> list[list[dict[str, str]]]:
    """Group tool_call + tool messages together so trimming never splits them."""
    units: list[list[dict[str, str]]] = []
    idx = 0
    while idx < len(messages):
        msg = messages[idx]
        if msg.get("role") == "assistant_tool_call" and idx + 1 < len(messages) and messages[idx + 1].get("role") == "tool":
            units.append([msg, messages[idx + 1]])
            idx += 2
        else:
            units.append([msg])
            idx += 1
    return units


def ingest_node(state: ContextState) -> dict[str, object]:
    """Append incoming messages to both working context and immutable audit log."""
    incoming = state["incoming_messages"]
    return {
        "working_messages": incoming,
        "audit_log": incoming,
        "incoming_messages": [],
    }


def route_compaction(state: ContextState) -> Literal["compact", "pack"]:
    """Trigger compaction only when working messages exceed the high-water mark."""
    if estimate_tokens(state["working_messages"]) > state["compact_threshold"]:
        return "compact"
    return "pack"


def compact_context_node(state: ContextState) -> dict[str, object]:
    """Fold older atomic units into summary and shrink working_messages via Overwrite."""
    units = group_atomic_units(state["working_messages"])
    keep_units = 2  # Low-water retention target
    if len(units) <= keep_units:
        return {}

    evicted_msgs = [m for unit in units[:-keep_units] for m in unit]
    kept_msgs = [m for unit in units[-keep_units:] for m in unit]

    digest = " | ".join(f"{m['role']}: {m['content']}" for m in evicted_msgs)
    merged_summary = f"{state['summary']} | {digest}".strip(" |")
    return {
        "summary": merged_summary,
        "working_messages": Overwrite(kept_msgs),
    }


def pack_prompt_view_node(state: ContextState) -> dict[str, list[dict[str, str]]]:
    """Build the strictly bounded prompt view from system + summary + newest intact units."""
    header: list[dict[str, str]] = [{"role": "system", "content": state["system_prompt"]}]
    if state["summary"]:
        header.append({"role": "summary", "content": state["summary"]})

    used = estimate_tokens(header)
    selected_units: list[list[dict[str, str]]] = []
    for unit in reversed(group_atomic_units(state["working_messages"])):
        cost = estimate_tokens(unit)
        if used + cost > state["token_budget"]:
            break
        selected_units.append(unit)
        used += cost

    selected_units.reverse()
    packed = header + [m for unit in selected_units for m in unit]
    return {"prompt_view": packed}


def build_context_graph():
    """Compile the context management pipeline."""
    builder = StateGraph(ContextState)
    builder.add_node("ingest", ingest_node)
    builder.add_node("compact", compact_context_node)
    builder.add_node("pack", pack_prompt_view_node)

    builder.add_edge(START, "ingest")
    builder.add_conditional_edges("ingest", route_compaction, ["compact", "pack"])
    builder.add_edge("compact", "pack")
    builder.add_edge("pack", END)
    return builder.compile()


def main() -> None:
    """Run offline context management verification."""
    print("=== Context Management Demo ===")
    graph = build_context_graph()

    initial_messages = [
        {"role": "user", "content": "My name is Asha and I use Postgres for analytics."},
        {"role": "assistant", "content": "Noted: Postgres analytics stack."},
        {"role": "assistant_tool_call", "content": "query_latency(service='orders')"},
        {"role": "tool", "content": "avg_ms=142 p99_ms=480 rows=120000"},
        {"role": "user", "content": "Focus on reducing p99 latency under 250ms."},
        {"role": "assistant", "content": "Check composite index on (customer_id, created_at)."},
    ]

    result = graph.invoke(
        {
            "system_prompt": "Be concise.",
            "summary": "",
            "incoming_messages": initial_messages,
            "working_messages": [],
            "audit_log": [],
            "token_budget": 140,
            "compact_threshold": 45,
            "prompt_view": [],
        }
    )

    roles = [m["role"] for m in result["prompt_view"]]
    used_tokens = estimate_tokens(result["prompt_view"])
    print(f"Audit log count (preserved): {len(result['audit_log'])}")
    print(f"Working messages (compacted): {len(result['working_messages'])}")
    print(f"Summary: {result['summary']}")
    print(f"Prompt view roles: {roles}")
    print(f"Prompt estimated tokens: {used_tokens} / budget {result['token_budget']}")

    # Audit log keeps everything while working_messages shrinks via Overwrite.
    assert len(result["audit_log"]) == len(initial_messages)
    assert len(result["working_messages"]) == 2
    assert "Asha" in result["summary"]
    # Tool call and tool result were evicted together (neither orphaned in working_messages).
    working_roles = {m["role"] for m in result["working_messages"]}
    assert "assistant_tool_call" not in working_roles
    assert "tool" not in working_roles
    # Prompt view always respects token budget and pins system + summary.
    assert used_tokens <= result["token_budget"]
    assert roles[0] == "system"
    assert roles[1] == "summary"

    print("All context management assertions passed.")


if __name__ == "__main__":
    main()

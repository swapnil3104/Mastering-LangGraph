"""Using operator.add as a reducer to accumulate logs across parallel nodes.

Because `check_schema` and `check_permissions` execute concurrently in the
same super-step and both write to `logs`, an unannotated `list[str]` field
would raise `InvalidUpdateError`. Attaching `operator.add` converts the channel
to a `BinaryOperatorAggregate` that concatenates both updates safely.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class AuditState(TypedDict):
    """State holding an audit identifier and an append-only list of logs."""

    input_id: str
    logs: Annotated[list[str], operator.add]


def check_schema(state: AuditState) -> dict[str, Any]:
    """Emit a schema validation log entry (runs in parallel)."""
    return {"logs": [f"schema_ok:{state['input_id']}"]}


def check_permissions(state: AuditState) -> dict[str, Any]:
    """Emit a permission check log entry (runs in parallel)."""
    return {"logs": [f"permissions_ok:{state['input_id']}"]}


def finalize(state: AuditState) -> dict[str, Any]:
    """Append a final summary entry after both parallel checks complete."""
    return {"logs": [f"done({len(state['logs'])} checks)"]}


def build_graph() -> CompiledStateGraph[Any, Any, Any, Any]:
    """Construct and compile the parallel fan-out/fan-in audit graph."""
    builder = StateGraph(AuditState)
    builder.add_node("check_schema", check_schema)
    builder.add_node("check_permissions", check_permissions)
    builder.add_node("finalize", finalize)

    # Fan-out: both checks run in the same super-step.
    builder.add_edge(START, "check_schema")
    builder.add_edge(START, "check_permissions")
    # Fan-in: wait until both parallel branches finish before finalizing.
    builder.add_edge(["check_schema", "check_permissions"], "finalize")
    builder.add_edge("finalize", END)
    return builder.compile()


if __name__ == "__main__":
    app = build_graph()
    print(app.invoke({"input_id": "doc-42", "logs": []}))

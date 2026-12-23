"""Offline Tool Approval example using langgraph>=1.0.0.

Demonstrates:
- Risk-tiered policy gate (safe read-only tools auto-execute; unknown/write tools pause).
- Dynamic ``interrupt()`` exposing exact tool name, args, and risk rationale.
- Reviewer actions: ``approve``, ``edit`` (non-mutating arg patch + validation), and ``reject``.
- Separate execution node preventing duplicate tool execution on replay.

No LLM API keys or network access required.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Callable, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


# ---------------------------------------------------------------------------
# Simulated offline tools (fail-closed policy classification)
# ---------------------------------------------------------------------------

SAFE_READ_TOOLS = frozenset({"search_kb"})
EXECUTED_LOG: list[str] = []


def tool_search_kb(query: str) -> str:
    return f"Found 2 KB articles for '{query}'"


def tool_issue_refund(order_id: str, amount: float, idempotency_key: str) -> str:
    EXECUTED_LOG.append(idempotency_key)
    return f"Refunded ${amount:.2f} for {order_id} (idempotency={idempotency_key})"


def tool_send_email(to: str, subject: str, idempotency_key: str) -> str:
    EXECUTED_LOG.append(idempotency_key)
    return f"Sent email '{subject}' to {to} (idempotency={idempotency_key})"


TOOL_REGISTRY: dict[str, Callable[..., str]] = {
    "search_kb": tool_search_kb,
    "issue_refund": tool_issue_refund,
    "send_email": tool_send_email,
}


def validate_tool_args(tool_name: str, args: dict[str, Any]) -> None:
    """Validate original or human-edited tool arguments before execution."""
    if tool_name not in TOOL_REGISTRY:
        raise ValueError(f"Unknown tool: {tool_name!r}")
    if tool_name == "issue_refund":
        amount = float(args.get("amount", 0))
        if amount <= 0 or amount > 500.0:
            raise ValueError(f"Refund amount {amount} must be between 0 and 500.")
    if tool_name == "send_email":
        to_addr = str(args.get("to", ""))
        if "@" not in to_addr:
            raise ValueError(f"Invalid recipient email address: {to_addr!r}")


# ---------------------------------------------------------------------------
# Graph state & nodes
# ---------------------------------------------------------------------------


class ToolCallSpec(TypedDict):
    id: str
    name: str
    args: dict[str, Any]


class ToolAgentState(TypedDict):
    """State carrying proposed vs active tool call, result, and audit log."""

    request: str
    proposed_tool_call: ToolCallSpec
    active_tool_call: ToolCallSpec | None
    executed: bool
    tool_result: str
    rejection_reason: str
    audit_log: Annotated[list[str], operator.add]


def policy_gate(state: ToolAgentState) -> Command[Literal["execute_tool", "tool_review"]]:
    """Allow-list safe read-only tools; fail closed for everything else."""
    call = state["proposed_tool_call"]
    if call["name"] in SAFE_READ_TOOLS:
        return Command(
            goto="execute_tool",
            update={
                "active_tool_call": call,
                "audit_log": [f"policy: auto-approved safe tool '{call['name']}'"],
            },
        )
    return Command(
        goto="tool_review",
        update={
            "audit_log": [f"policy: paused sensitive tool '{call['name']}' for review"],
        },
    )


def tool_review(
    state: ToolAgentState,
) -> Command[Literal["execute_tool", "handle_rejection"]]:
    """Pause via interrupt() so a human can approve, edit args, or reject."""
    call = state["proposed_tool_call"]
    decision = interrupt(
        {
            "tool_call_id": call["id"],
            "tool_name": call["name"],
            "args": call["args"],
            "risk_reason": f"Tool '{call['name']}' is not on the read-only allow-list.",
            "allowed_actions": ["approve", "edit", "reject"],
        }
    )

    action = str(decision.get("action", "")).strip().lower()
    reviewer = str(decision.get("reviewer", "unknown"))

    if action == "approve":
        validate_tool_args(call["name"], call["args"])
        return Command(
            goto="execute_tool",
            update={
                "active_tool_call": call,
                "audit_log": [f"{call['id']}: approved verbatim by {reviewer}"],
            },
        )

    if action == "edit":
        patch = decision.get("args")
        if not isinstance(patch, dict) or not patch:
            raise ValueError("Edit action requires a non-empty 'args' dictionary.")
        # Build a new dict so the original proposed_tool_call stays intact for auditing.
        edited_args = {**call["args"], **patch}
        validate_tool_args(call["name"], edited_args)
        edited_call: ToolCallSpec = {
            "id": call["id"],
            "name": call["name"],
            "args": edited_args,
        }
        return Command(
            goto="execute_tool",
            update={
                "active_tool_call": edited_call,
                "audit_log": [
                    f"{call['id']}: edited by {reviewer} ({call['args']} -> {edited_args})"
                ],
            },
        )

    if action == "reject":
        feedback = str(decision.get("feedback", "Denied by reviewer")).strip()
        return Command(
            goto="handle_rejection",
            update={
                "active_tool_call": None,
                "rejection_reason": f"{reviewer}: {feedback}",
                "audit_log": [f"{call['id']}: rejected by {reviewer} ({feedback})"],
            },
        )

    raise ValueError(f"Unsupported action: {action!r}")


def execute_tool(state: ToolAgentState) -> dict:
    """Execute the approved (or edited) tool call in an isolated node."""
    call = state["active_tool_call"]
    assert call is not None, "execute_tool called without an active_tool_call"
    fn = TOOL_REGISTRY[call["name"]]
    kwargs = dict(call["args"])
    if call["name"] not in SAFE_READ_TOOLS:
        kwargs["idempotency_key"] = f"{call['name']}:{call['id']}"
    result = fn(**kwargs)
    return {
        "executed": True,
        "tool_result": result,
        "audit_log": [f"{call['id']}: executed '{call['name']}'"],
    }


def handle_rejection(state: ToolAgentState) -> dict:
    """Emit a synthetic rejection result without executing any tool."""
    call = state["proposed_tool_call"]
    return {
        "executed": False,
        "tool_result": f"Tool '{call['name']}' rejected by {state['rejection_reason']}",
        "audit_log": [f"{call['id']}: skipped execution after rejection"],
    }


def build_tool_approval_graph():
    builder = StateGraph(ToolAgentState)
    builder.add_node("policy_gate", policy_gate)
    builder.add_node("tool_review", tool_review)
    builder.add_node("execute_tool", execute_tool)
    builder.add_node("handle_rejection", handle_rejection)

    builder.add_edge(START, "policy_gate")
    builder.add_edge("execute_tool", END)
    builder.add_edge("handle_rejection", END)
    return builder.compile(checkpointer=InMemorySaver())


def make_state(request: str, call: ToolCallSpec) -> ToolAgentState:
    return {
        "request": request,
        "proposed_tool_call": call,
        "active_tool_call": None,
        "executed": False,
        "tool_result": "",
        "rejection_reason": "",
        "audit_log": [],
    }


if __name__ == "__main__":
    EXECUTED_LOG.clear()
    graph = build_tool_approval_graph()

    print("=== Case 1: Safe read-only tool (auto-approved) ===")
    cfg1 = {"configurable": {"thread_id": "tool-1"}}
    res1 = graph.invoke(
        make_state(
            "Check return policy",
            {"id": "call-1", "name": "search_kb", "args": {"query": "return policy"}},
        ),
        cfg1,
    )
    assert "__interrupt__" not in res1
    assert res1["executed"] is True
    assert "return policy" in res1["tool_result"]
    print(f"Tool: search_kb | Executed: {res1['executed']} | Result: {res1['tool_result']}")

    print("\n=== Case 2: Sensitive refund tool (paused -> edited -> executed) ===")
    cfg2 = {"configurable": {"thread_id": "tool-2"}}
    p2 = graph.invoke(
        make_state(
            "Refund damaged item",
            {
                "id": "call-2",
                "name": "issue_refund",
                "args": {"order_id": "ORD-44", "amount": 180.0},
            },
        ),
        cfg2,
    )
    assert "__interrupt__" in p2
    intr2 = p2["__interrupt__"][0].value
    print(f"Pending review: {intr2['tool_name']} | args={intr2['args']}")

    res2 = graph.invoke(
        Command(
            resume={
                "action": "edit",
                "reviewer": "support-lead",
                "args": {"amount": 50.0},
            }
        ),
        cfg2,
    )
    assert res2["executed"] is True
    assert res2["proposed_tool_call"]["args"]["amount"] == 180.0  # Original preserved
    assert res2["active_tool_call"]["args"]["amount"] == 50.0  # Edited executed
    assert "$50.00" in res2["tool_result"]
    assert EXECUTED_LOG.count("issue_refund:call-2") == 1
    print(f"Executed: {res2['executed']} | Result: {res2['tool_result']}")

    print("\n=== Case 3: Sensitive email tool (paused -> rejected) ===")
    cfg3 = {"configurable": {"thread_id": "tool-3"}}
    p3 = graph.invoke(
        make_state(
            "Send blast email",
            {
                "id": "call-3",
                "name": "send_email",
                "args": {"to": "all@example.com", "subject": "Promo"},
            },
        ),
        cfg3,
    )
    assert "__interrupt__" in p3
    intr3 = p3["__interrupt__"][0].value
    print(f"Pending review: {intr3['tool_name']} | args={intr3['args']}")

    res3 = graph.invoke(
        Command(
            resume={
                "action": "reject",
                "reviewer": "ops-lead",
                "feedback": "Too broad recipient list",
            }
        ),
        cfg3,
    )
    assert res3["executed"] is False
    assert "send_email:call-3" not in EXECUTED_LOG
    print(f"Executed: {res3['executed']} | Result: {res3['tool_result']}")

    print("\nAll tool approval assertions passed.")

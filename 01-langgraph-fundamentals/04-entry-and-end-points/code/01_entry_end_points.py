"""Demonstrating START/END sentinels and conditional early termination.

Uses explicit `START` and `END` edges (preferred over legacy `set_entry_point`
and `set_finish_point` aliases) so the graph cleanly handles branching exits.
"""

from __future__ import annotations

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class AuthState(TypedDict):
    """Request authentication state routed toward either `serve` or `deny`."""

    user: str
    is_authorized: bool
    status: str


def check_user(state: AuthState) -> dict[str, bool]:
    """Check whether the incoming user belongs to the static allowlist."""
    allowed = state["user"] in {"alice", "bob"}
    return {"is_authorized": allowed}


def route_after_check(state: AuthState) -> Literal["serve", "deny"]:
    """Select the next node based on the boolean authorization flag."""
    return "serve" if state["is_authorized"] else "deny"


def serve_request(state: AuthState) -> dict[str, str]:
    """Produce a success response for authorized users."""
    return {"status": f"200 OK — welcome {state['user']}"}


def deny_request(state: AuthState) -> dict[str, str]:
    """Produce an early-exit rejection response for unauthorized users."""
    return {"status": f"403 Forbidden — {state['user']}"}


def build_graph() -> CompiledStateGraph:
    """Wire START -> check_user -> (serve | deny) -> END and compile."""
    builder = StateGraph(AuthState)
    builder.add_node("check_user", check_user)
    builder.add_node("serve", serve_request)
    builder.add_node("deny", deny_request)

    # Prefer explicit START/END edges over set_entry_point/set_finish_point.
    builder.add_edge(START, "check_user")

    # Explicit path_map ensures Mermaid renders both conditional outcomes clearly.
    builder.add_conditional_edges(
        "check_user",
        route_after_check,
        {"serve": "serve", "deny": "deny"},
    )
    builder.add_edge("serve", END)
    builder.add_edge("deny", END)
    return builder.compile()


def main() -> None:
    """Test both authorized and unauthorized paths through the graph."""
    app = build_graph()
    for user in ("alice", "mallory"):
        result = app.invoke({"user": user, "is_authorized": False, "status": ""})
        print(result)


if __name__ == "__main__":
    main()

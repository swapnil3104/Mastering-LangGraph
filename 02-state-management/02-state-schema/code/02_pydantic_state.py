"""State schema defined using Pydantic BaseModel for runtime validation.

Pydantic schemas validate incoming inputs and coerce values at graph
boundaries, making them ideal when strict data integrity constraints
(min_length, numeric bounds, custom validators) must be enforced at runtime.
Inside nodes, state is accessed via attribute syntax (`state.priority`).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, ValidationError

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class TicketState(BaseModel):
    """Validated support-ticket state with field constraints and defaults."""

    subject: str = Field(min_length=3)
    priority: int = Field(default=2, ge=1, le=5)
    summary: str = ""


def format_ticket(state: TicketState) -> dict[str, Any]:
    """Format a concise ticket summary using attribute access on BaseModel."""
    return {"summary": f"[P{state.priority}] {state.subject}"}


def build_graph() -> CompiledStateGraph[Any, Any, Any, Any]:
    """Construct and compile the ticket-formatting graph."""
    builder = StateGraph(TicketState)
    builder.add_node("format_ticket", format_ticket)
    builder.add_edge(START, "format_ticket")
    builder.add_edge("format_ticket", END)
    return builder.compile()


if __name__ == "__main__":
    app = build_graph()
    print("Valid:", app.invoke({"subject": "Login issue", "priority": 1}))

    # Invalid input violates `min_length=3` and `le=5`, raising ValidationError.
    try:
        app.invoke({"subject": "Hi", "priority": 9})
    except ValidationError as exc:
        print("Validation error as expected:", exc)
    except Exception as exc:
        print("Validation error as expected:", exc)

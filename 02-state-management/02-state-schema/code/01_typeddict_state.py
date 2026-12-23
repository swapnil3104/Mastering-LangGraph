"""State schema defined using typing.TypedDict with NotRequired optional fields.

TypedDict is the recommended default in LangGraph for most production graphs
because it gives strong static type checking with zero runtime validation
overhead. Use `NotRequired[T]` (or `total=False`) for keys populated later
by nodes rather than supplied at graph invocation time.
"""

from __future__ import annotations

from typing import Any, NotRequired, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class ProfileState(TypedDict):
    """Lightweight dictionary-backed state schema with an optional output key."""

    username: str
    role: str
    # Populated by `greet_user`, so callers do not need to supply it upfront.
    greeting: NotRequired[str]


def greet_user(state: ProfileState) -> dict[str, Any]:
    """Generate a greeting message from the user's profile fields."""
    return {"greeting": f"Hi {state['username']} ({state['role']})!"}


def build_graph() -> CompiledStateGraph[Any, Any, Any, Any]:
    """Construct and compile the greeting graph."""
    builder = StateGraph(ProfileState)
    builder.add_node("greet_user", greet_user)
    builder.add_edge(START, "greet_user")
    builder.add_edge("greet_user", END)
    return builder.compile()


if __name__ == "__main__":
    app = build_graph()
    # `greeting` can be omitted on input because it is marked NotRequired.
    print(app.invoke({"username": "swapnil", "role": "engineer"}))

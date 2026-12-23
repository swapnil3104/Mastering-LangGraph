"""Hello LangGraph: your first runnable stateful graph (offline, no API key).

Walks through the four-step LangGraph rhythm:
1. Define a typed ``State`` schema with ``TypedDict``.
2. Implement node functions that return partial state update dictionaries.
3. Wire nodes and edges on a ``StateGraph`` using ``START`` and ``END``.
4. Compile the graph and execute it with ``invoke()``.

Run from the repository root:
    python 00-foundations/04-first-langgraph-program/code/01_hello_langgraph.py
"""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph


class GreetingState(TypedDict):
    """Shared state schema passed across every node in the greeting graph.

    Attributes:
        name: Recipient name provided in the initial input.
        greeting: Message built progressively by the graph nodes.
    """

    name: str
    greeting: str


def create_greeting(state: GreetingState) -> dict[str, Any]:
    """Create a friendly base greeting from the input ``name``.

    Returns only the ``greeting`` key rather than mutating ``state`` in place.
    """
    name = state.get("name", "Developer").strip() or "Developer"
    return {"greeting": f"Hello, {name}! Welcome to Mastering LangGraph."}


def emphasize(state: GreetingState) -> dict[str, Any]:
    """Append an enthusiastic closing note to the existing greeting."""
    current_greeting = state.get("greeting", "")
    return {"greeting": f"{current_greeting} Let's build stateful AI workflows."}


def build_app() -> Any:
    """Construct and compile the two-node greeting ``StateGraph``.

    Returns:
        A compiled LangGraph runnable ready for ``invoke()`` or ``stream()``.
    """
    builder = StateGraph(GreetingState)

    # Register node functions under readable names.
    builder.add_node("create_greeting", create_greeting)
    builder.add_node("emphasize", emphasize)

    # Connect nodes into a linear pipeline: START -> create_greeting -> emphasize -> END.
    builder.add_edge(START, "create_greeting")
    builder.add_edge("create_greeting", "emphasize")
    builder.add_edge("emphasize", END)

    return builder.compile()


def main() -> int:
    """Run the compiled greeting graph and display the final greeting."""
    try:
        app = build_app()
        output = app.invoke({"name": "Developer", "greeting": ""})
        print(output["greeting"])
        return 0
    except Exception as exc:  # pragma: no cover - defensive CLI error handling
        print(f"Error running hello graph: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

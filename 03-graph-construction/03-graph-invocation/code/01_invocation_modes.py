"""Comparing invoke(), batch(), stream(values/updates), and ainvoke().

Demonstrates the core execution interfaces exposed by a compiled LangGraph
``CompiledStateGraph`` using a deterministic two-step arithmetic pipeline.
"""

from __future__ import annotations

import asyncio
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class NumberState(TypedDict):
    """State carried through the ``square -> tag`` pipeline."""

    n: int
    label: str


def square(state: NumberState) -> dict[str, int]:
    """Square the input integer."""
    return {"n": state["n"] ** 2}


def tag(state: NumberState) -> dict[str, str]:
    """Annotate the current number with its parity label."""
    parity = "even" if state["n"] % 2 == 0 else "odd"
    return {"label": f"{state['n']} ({parity})"}


def build_graph() -> CompiledStateGraph:
    """Build and compile the ``square -> tag`` demonstration graph."""
    builder = StateGraph(NumberState)
    builder.add_node("square", square)
    builder.add_node("tag", tag)
    builder.add_edge(START, "square")
    builder.add_edge("square", "tag")
    builder.add_edge("tag", END)
    return builder.compile()


async def main() -> None:
    """Run the compiled graph across sync, batch, streaming, and async modes."""
    app = build_graph()

    # 1. Synchronous single execution: returns the final merged state.
    print("=== invoke() ===")
    print(app.invoke({"n": 4, "label": ""}))

    # 2. Synchronous batch execution: processes multiple inputs concurrently
    #    using a thread pool (tune with config={"max_concurrency": N}).
    print("\n=== batch() ===")
    print(
        app.batch(
            [{"n": 2, "label": ""}, {"n": 3, "label": ""}, {"n": 5, "label": ""}]
        )
    )

    # 3. Streaming incremental deltas: emits {node_name: partial_update}
    #    after each node completes.
    print("\n=== stream(stream_mode='updates') ===")
    for chunk in app.stream({"n": 6, "label": ""}, stream_mode="updates"):
        print(chunk)

    # 4. Streaming full state snapshots: emits the initial state and the full
    #    merged state after each super-step.
    print("\n=== stream(stream_mode='values') ===")
    for snapshot in app.stream({"n": 6, "label": ""}, stream_mode="values"):
        print(snapshot)

    # 5. Asynchronous single execution: ideal for FastAPI / async services.
    print("\n=== ainvoke() ===")
    print(await app.ainvoke({"n": 7, "label": ""}))


if __name__ == "__main__":
    asyncio.run(main())

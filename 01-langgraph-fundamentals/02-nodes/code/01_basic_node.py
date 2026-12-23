"""Basic single-node LangGraph example.

Demonstrates the minimal contract of a LangGraph node: accept the current
state snapshot and return a partial dictionary containing only the keys
this node modifies.
"""

from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class NoteState(TypedDict):
    """State schema holding raw input and normalized output text."""

    raw_text: str
    cleaned_text: str


def clean_text(state: NoteState) -> dict[str, str]:
    """Trim outer whitespace and collapse repeated internal spaces."""
    collapsed = " ".join(state["raw_text"].split())
    # Return a partial update dict so untouched channels remain unmodified.
    return {"cleaned_text": collapsed}


def build_graph() -> CompiledStateGraph:
    """Register the single node between START and END and compile."""
    builder = StateGraph(NoteState)
    builder.add_node("clean_text", clean_text)
    builder.add_edge(START, "clean_text")
    builder.add_edge("clean_text", END)
    return builder.compile()


def main() -> None:
    """Run the compiled single-node graph on sample whitespace-heavy text."""
    app = build_graph()
    result = app.invoke({"raw_text": "  Hello   from   LangGraph!  ", "cleaned_text": ""})
    print(result)


if __name__ == "__main__":
    main()

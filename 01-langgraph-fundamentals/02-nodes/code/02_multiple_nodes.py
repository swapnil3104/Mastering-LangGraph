"""Multiple single-responsibility nodes cooperating on a shared state schema.

Each node owns a single output key, making it easy to test nodes in isolation
and safely reorganize independent nodes into parallel branches later.
"""

from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class ArticleState(TypedDict):
    """Shared article pipeline state written incrementally across three nodes."""

    title: str
    body: str
    slug: str
    char_count: int
    preview: str


def make_slug(state: ArticleState) -> dict[str, str]:
    """Derive a lowercase, hyphen-delimited URL slug from `title`."""
    slug = "-".join(state["title"].lower().strip().split())
    return {"slug": slug}


def measure_body(state: ArticleState) -> dict[str, int]:
    """Compute the character length of `body` independently of `slug`."""
    return {"char_count": len(state["body"])}


def build_preview(state: ArticleState) -> dict[str, str]:
    """Combine `slug`, `char_count`, and a truncated `body` snippet."""
    snippet = state["body"][:40] + ("..." if len(state["body"]) > 40 else "")
    return {"preview": f"[{state['slug']}] ({state['char_count']} chars): {snippet}"}


def build_graph() -> CompiledStateGraph:
    """Wire three cooperating nodes sequentially and compile the graph."""
    builder = StateGraph(ArticleState)
    builder.add_node("make_slug", make_slug)
    builder.add_node("measure_body", measure_body)
    builder.add_node("build_preview", build_preview)

    # Sequential execution guarantees `slug` and `char_count` exist before `build_preview`.
    builder.add_edge(START, "make_slug")
    builder.add_edge("make_slug", "measure_body")
    builder.add_edge("measure_body", "build_preview")
    builder.add_edge("build_preview", END)
    return builder.compile()


def main() -> None:
    """Invoke the article pipeline and print the formatted preview."""
    app = build_graph()
    result = app.invoke(
        {
            "title": "Mastering LangGraph Nodes",
            "body": "Nodes are simple Python functions that return partial updates to shared state.",
            "slug": "",
            "char_count": 0,
            "preview": "",
        }
    )
    print(result["preview"])


if __name__ == "__main__":
    main()

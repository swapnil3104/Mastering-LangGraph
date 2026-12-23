"""Custom reducer examples: deduplicating list union and max-value merge.

Custom reducers let you express domain-specific conflict resolution directly
in the schema. Keep reducers pure (no in-place mutation of `existing`),
deterministic, and ideally commutative/associative so parallel branch ordering
never causes unexpected behavior.
"""

from __future__ import annotations

from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


def merge_unique(existing: list[str], incoming: list[str]) -> list[str]:
    """Preserve insertion order while removing duplicate entries.

    Copies `existing` into a new list rather than mutating it in place so
    previous checkpoint snapshots remain uncorrupted.
    """
    seen = set(existing)
    merged = list(existing)
    for item in incoming:
        if item not in seen:
            seen.add(item)
            merged.append(item)
    return merged


def keep_max(existing: float, incoming: float) -> float:
    """Keep the highest observed confidence score (commutative & associative)."""
    return max(existing, incoming)


class SearchState(TypedDict):
    """Hybrid search state combining results from parallel retrievers."""

    tags: Annotated[list[str], merge_unique]
    best_score: Annotated[float, keep_max]


def lexical_search(state: SearchState) -> dict[str, Any]:
    """Simulate a BM25/keyword search branch."""
    return {"tags": ["langgraph", "python"], "best_score": 0.72}


def semantic_search(state: SearchState) -> dict[str, Any]:
    """Simulate a vector/embedding search branch."""
    return {"tags": ["python", "agents", "memory"], "best_score": 0.89}


def build_graph() -> CompiledStateGraph[Any, Any, Any, Any]:
    """Construct and compile the parallel hybrid-search graph."""
    builder = StateGraph(SearchState)
    builder.add_node("lexical_search", lexical_search)
    builder.add_node("semantic_search", semantic_search)
    builder.add_edge(START, "lexical_search")
    builder.add_edge(START, "semantic_search")
    builder.add_edge(["lexical_search", "semantic_search"], END)
    return builder.compile()


if __name__ == "__main__":
    app = build_graph()
    print(app.invoke({"tags": [], "best_score": 0.0}))

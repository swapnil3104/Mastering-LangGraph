"""Semantic memory example using InMemoryStore with a deterministic offline embedder.

Demonstrates:
- Configuring ``InMemoryStore(index={"embed": ..., "dims": ..., "fields": ...})``.
- Building a zero-network, zero-API-key deterministic vector embedder so semantic
  similarity search runs reproducibly in any environment.
- Performing natural-language similarity recall with ``store.search(ns, query=..., limit=...)``.
- Combining vector similarity with structured ``filter={...}`` constraints.
- Integrating semantic recall into a LangGraph node via ``Runtime.store``.

Runs completely offline with zero API keys or network calls.
Requires: ``langgraph>=1.0.0``.

Run:
    python 08-memory-and-persistence/07-semantic-memory/code/01_semantic_memory.py
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore

# Concept buckets allow a deterministic offline embedder to mimic semantic proximity
# across synonyms and related terms without calling an external embedding API.
_CONCEPT_AXES: tuple[tuple[str, ...], ...] = (
    ("food", "eat", "diet", "vegetarian", "vegan", "meal", "dinner", "allergy", "peanut"),
    ("travel", "flight", "airline", "hotel", "window", "seat", "trip", "airport"),
    ("code", "python", "langgraph", "async", "typing", "lint", "test", "pytest"),
    ("music", "song", "jazz", "piano", "concert", "playlist", "album"),
    ("finance", "budget", "invoice", "tax", "expense", "currency", "usd", "eur"),
    ("schedule", "meeting", "calendar", "morning", "timezone", "utc", "deadline"),
    ("sport", "run", "marathon", "gym", "cycling", "swim", "workout"),
    ("health", "sleep", "coffee", "tea", "caffeine", "water", "walk"),
)

EMBED_DIMS = len(_CONCEPT_AXES)


def deterministic_embed(texts: list[str]) -> list[list[float]]:
    """Convert strings to L2-normalized semantic vectors offline."""
    vectors: list[list[float]] = []
    for text in texts:
        tokens = re.findall(r"[a-z]+", text.lower())
        raw = [0.0] * EMBED_DIMS
        for axis_idx, keywords in enumerate(_CONCEPT_AXES):
            for token in tokens:
                if token in keywords:
                    raw[axis_idx] += 1.0
        norm = math.sqrt(sum(v * v for v in raw))
        if norm > 0.0:
            raw = [v / norm for v in raw]
        vectors.append(raw)
    return vectors


@dataclass(frozen=True)
class RecallContext:
    """User identifier scoping semantic memory lookups."""

    user_id: str


class RecallState(TypedDict):
    """State carrying a user question and retrieved semantic memories."""

    query: str
    category_filter: str | None
    recalled: list[str]


def recall_node(state: RecallState, runtime: Runtime[RecallContext]) -> dict[str, list[str]]:
    """Retrieve the top semantically relevant memories for ``state['query']``."""
    assert runtime.store is not None
    namespace = ("users", runtime.context.user_id, "memories")
    search_filter = (
        {"category": state["category_filter"]} if state["category_filter"] else None
    )
    items = runtime.store.search(
        namespace,
        query=state["query"],
        filter=search_filter,
        limit=2,
    )
    return {"recalled": [item.value["text"] for item in items]}


def main() -> None:
    """Seed memories, run semantic recall queries, and verify top rankings."""
    store = InMemoryStore(
        index={
            "embed": deterministic_embed,
            "dims": EMBED_DIMS,
            "fields": ["text"],
        }
    )

    ns = ("users", "alice", "memories")
    store.put(
        ns,
        "mem-diet",
        {"text": "User is vegetarian and has a peanut allergy.", "category": "personal"},
    )
    store.put(
        ns,
        "mem-travel",
        {"text": "Prefers a window seat on every morning flight.", "category": "travel"},
    )
    store.put(
        ns,
        "mem-code",
        {"text": "Writes strict Python typing and runs pytest checks.", "category": "work"},
    )
    store.put(
        ns,
        "mem-music",
        {"text": "Enjoys live jazz piano concerts on weekends.", "category": "personal"},
    )

    # Wire semantic store into a LangGraph workflow.
    builder = StateGraph(RecallState, context_schema=RecallContext)
    builder.add_node("recall", recall_node)
    builder.add_edge(START, "recall")
    builder.add_edge("recall", END)
    graph = builder.compile(store=store)

    # Query 1: phrasing uses "dinner" / "meal", matching "vegetarian" / "peanut" axis.
    food_res = graph.invoke(
        {"query": "Recommend a safe dinner meal", "category_filter": None, "recalled": []},
        context=RecallContext(user_id="alice"),
    )
    print("Food recall:", food_res["recalled"])
    assert "vegetarian" in food_res["recalled"][0].lower()

    # Query 2: airline / airport phrasing retrieves the travel preference first.
    travel_res = graph.invoke(
        {"query": "Book my airport airline ticket", "category_filter": "travel", "recalled": []},
        context=RecallContext(user_id="alice"),
    )
    print("Travel recall:", travel_res["recalled"])
    assert len(travel_res["recalled"]) == 1
    assert "window seat" in travel_res["recalled"][0].lower()

    # Query 3: direct store.search exposes similarity scores.
    scored = store.search(ns, query="LangGraph async testing", limit=2)
    print("Top code match score:", scored[0].score, "->", scored[0].value["text"])
    assert "python" in scored[0].value["text"].lower()
    assert scored[0].score is not None and scored[0].score > 0.0

    print("Semantic memory assertions passed.")


if __name__ == "__main__":
    main()

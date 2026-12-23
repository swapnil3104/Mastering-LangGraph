"""Memory storage example: namespace hierarchies, CRUD, and metadata filtering.

Demonstrates:
- Designing multi-tenant hierarchical namespaces in ``InMemoryStore``.
- Full CRUD lifecycle: ``put``, ``get``, ``search``, ``delete``, ``list_namespaces``.
- Filtering structured JSON values with ``filter={...}`` on ``store.search``.
- Using ``store`` inside a graph node via ``Runtime`` for clean separation of concerns.

Runs completely offline with zero API keys or network calls.
Requires: ``langgraph>=1.0.0``.

Run:
    python 08-memory-and-persistence/06-memory-storage/code/01_memory_storage.py
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore


@dataclass(frozen=True)
class TenantContext:
    """Identifies the active tenant and user for namespace scoping."""

    tenant_id: str
    user_id: str


class NotesState(TypedDict):
    """Minimal state carrying a query category and matched titles."""

    category: str
    matched_titles: list[str]


def fetch_notes(state: NotesState, runtime: Runtime[TenantContext]) -> dict[str, list[str]]:
    """Query structured user notes using namespace prefix + JSON metadata filter."""
    assert runtime.store is not None
    ns = (runtime.context.tenant_id, runtime.context.user_id, "notes")
    results = runtime.store.search(
        ns,
        filter={"category": state["category"], "active": True},
        limit=10,
    )
    return {"matched_titles": sorted(item.value["title"] for item in results)}


def main() -> None:
    """Run namespace CRUD, filtering, listing, and graph integration checks."""
    store = InMemoryStore()

    alice_notes = ("acme", "alice", "notes")
    alice_prefs = ("acme", "alice", "preferences")
    bob_notes = ("acme", "bob", "notes")

    # CREATE / UPDATE (put is an idempotent upsert).
    store.put(
        alice_notes,
        "note-1",
        {"title": "Postgres tuning", "category": "ops", "active": True},
    )
    store.put(
        alice_notes,
        "note-2",
        {"title": "Archived deploy checklist", "category": "ops", "active": False},
    )
    store.put(
        alice_notes,
        "note-3",
        {"title": "Prompt evaluation plan", "category": "ml", "active": True},
    )
    store.put(alice_prefs, "theme", {"mode": "dark"})
    store.put(
        bob_notes,
        "note-1",
        {"title": "Bob ops runbook", "category": "ops", "active": True},
    )

    # READ exact key.
    theme_item = store.get(alice_prefs, "theme")
    assert theme_item is not None and theme_item.value["mode"] == "dark"

    # LIST namespaces by prefix.
    alice_namespaces = store.list_namespaces(prefix=("acme", "alice"))
    print("Alice namespaces:", alice_namespaces)
    assert ("acme", "alice", "notes") in alice_namespaces
    assert ("acme", "alice", "preferences") in alice_namespaces
    assert ("acme", "bob", "notes") not in alice_namespaces

    # Graph integration with filtered search.
    builder = StateGraph(NotesState, context_schema=TenantContext)
    builder.add_node("fetch_notes", fetch_notes)
    builder.add_edge(START, "fetch_notes")
    builder.add_edge("fetch_notes", END)
    graph = builder.compile(store=store)

    res = graph.invoke(
        {"category": "ops", "matched_titles": []},
        context=TenantContext(tenant_id="acme", user_id="alice"),
    )
    print("Alice active ops notes:", res["matched_titles"])
    assert res["matched_titles"] == ["Postgres tuning"]

    # DELETE and verify removal.
    store.delete(alice_notes, "note-3")
    assert store.get(alice_notes, "note-3") is None

    print("Memory storage assertions passed.")


if __name__ == "__main__":
    main()

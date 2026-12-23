"""Send API and Dynamic Map-Reduce in LangGraph (v1.0+, offline, zero API keys).

Demonstrates:
1. Runtime-determined parallel fan-out via ``Send("map_document", payload)``.
2. Narrow private ``WorkerState`` isolated from ``OverallState``.
3. Safe concurrent aggregation using ``Annotated[list[...], operator.add]``.
4. Per-item error isolation so one bad document never aborts the batch.
5. Empty-list guard routing directly to ``reduce_results`` instead of stopping silently.
6. Deterministic sorting inside ``reduce_results``.
"""

from __future__ import annotations

import operator
import re
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send


class DocumentInput(TypedDict):
    """Single document entry supplied in the runtime batch."""

    doc_id: str
    text: str


class MappedDocResult(TypedDict):
    """Normalized per-document output appended to parent state."""

    doc_id: str
    status: str
    word_count: int
    preview: str


class OverallState(TypedDict):
    """Parent graph state holding the batch, collected worker outputs, and summary."""

    documents: list[DocumentInput]
    mapped_results: Annotated[list[MappedDocResult], operator.add]
    total_docs: int
    ok_count: int
    error_count: int
    total_words: int
    report: str


class WorkerState(TypedDict):
    """Private payload sent to each individual map_document worker."""

    doc_id: str
    text: str


def prepare_batch(state: OverallState) -> dict[str, object]:
    """Entry node (placeholder for chunking, deduplication, or planning)."""
    return {"total_docs": len(state["documents"])}


def fan_out_documents(state: OverallState) -> list[Send] | str:
    """Dynamically spawn one worker per document, or skip to reducer if empty."""
    docs = state["documents"]
    if not docs:
        # Guard: returning [] would halt execution silently before reduce_results.
        return "reduce_results"
    return [
        Send("map_document", {"doc_id": doc["doc_id"], "text": doc["text"]})
        for doc in docs
    ]


def map_document(state: WorkerState) -> dict[str, list[MappedDocResult]]:
    """Map worker: runs independently on a single document with error isolation."""
    doc_id = state["doc_id"]
    text = state["text"].strip()

    if not text:
        # Record per-item failure cleanly instead of crashing sibling workers.
        return {
            "mapped_results": [
                {"doc_id": doc_id, "status": "error", "word_count": 0, "preview": "empty_document"}
            ]
        }

    tokens = re.findall(r"[a-zA-Z0-9]+", text)
    preview = " ".join(tokens[:4])
    return {
        "mapped_results": [
            {"doc_id": doc_id, "status": "ok", "word_count": len(tokens), "preview": preview}
        ]
    }


def reduce_results(state: OverallState) -> dict[str, object]:
    """Reduce barrier: sort worker outputs deterministically and compute summary."""
    ordered = sorted(state["mapped_results"], key=lambda r: r["doc_id"])
    if not ordered:
        return {
            "ok_count": 0,
            "error_count": 0,
            "total_words": 0,
            "report": "No documents to process.",
        }

    ok_count = sum(1 for r in ordered if r["status"] == "ok")
    error_count = sum(1 for r in ordered if r["status"] != "ok")
    total_words = sum(r["word_count"] for r in ordered)
    ids = ", ".join(r["doc_id"] for r in ordered)
    return {
        "ok_count": ok_count,
        "error_count": error_count,
        "total_words": total_words,
        "report": f"Processed {len(ordered)} doc(s) [{ids}]: ok={ok_count}, errors={error_count}, words={total_words}",
    }


def build_map_reduce_graph():
    """Compile the dynamic Send map-reduce workflow."""
    builder = StateGraph(OverallState)
    builder.add_node("prepare_batch", prepare_batch)
    builder.add_node("map_document", map_document)
    builder.add_node("reduce_results", reduce_results)

    builder.add_edge(START, "prepare_batch")
    builder.add_conditional_edges(
        "prepare_batch",
        fan_out_documents,
        ["map_document", "reduce_results"],
    )
    builder.add_edge("map_document", "reduce_results")
    builder.add_edge("reduce_results", END)
    return builder.compile()


def _make_batch(docs: list[DocumentInput]) -> OverallState:
    return {
        "documents": docs,
        "mapped_results": [],
        "total_docs": 0,
        "ok_count": 0,
        "error_count": 0,
        "total_words": 0,
        "report": "",
    }


if __name__ == "__main__":
    graph = build_map_reduce_graph()

    batch_4 = [
        {"doc_id": "D3", "text": "LangGraph Send enables dynamic parallel fan out"},   # 7 words
        {"doc_id": "D1", "text": "State reducers prevent conflicts safely"},             # 5 words
        {"doc_id": "D4", "text": "   "},                                                 # empty -> error
        {"doc_id": "D2", "text": "Workers receive narrow private input payloads cleanly"},  # 7 words
    ]
    batch_1 = [{"doc_id": "ONLY", "text": "Single document batch test"}]                 # 4 words
    batch_0: list[DocumentInput] = []

    print("=== Dynamic Map-Reduce (Send API) Results ===")

    res4 = graph.invoke(_make_batch(batch_4), config={"max_concurrency": 4})
    ids4 = sorted(r["doc_id"] for r in res4["mapped_results"])
    print(f"  [batch_4] total_docs={res4['total_docs']} ok={res4['ok_count']} errors={res4['error_count']} total_words={res4['total_words']} | ids={ids4}")
    assert res4["total_docs"] == 4
    assert res4["ok_count"] == 3
    assert res4["error_count"] == 1
    assert res4["total_words"] == 19
    assert ids4 == ["D1", "D2", "D3", "D4"]

    res1 = graph.invoke(_make_batch(batch_1))
    print(f"  [batch_1] total_docs={res1['total_docs']} ok={res1['ok_count']} errors={res1['error_count']} total_words={res1['total_words']} | ids={['ONLY']}")
    assert res1["ok_count"] == 1
    assert res1["total_words"] == 4

    res0 = graph.invoke(_make_batch(batch_0))
    print(f"  [empty_0] total_docs={res0['total_docs']} ok={res0['ok_count']} errors={res0['error_count']} total_words={res0['total_words']} | report={res0['report']!r}")
    assert res0["total_docs"] == 0
    assert res0["report"] == "No documents to process."

    print("\nAll assertions passed.")

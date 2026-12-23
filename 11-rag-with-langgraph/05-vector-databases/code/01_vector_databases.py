"""Offline Vector Database Lifecycle & Pre-Filtering with LangGraph (>=1.0.0).

Demonstrates an in-memory multi-namespace vector store inside a StateGraph:
    START -> route_op -> (upsert | delete | pre_filter -> rank_top_k) -> END

Features idempotent upserts, dimension validation, deletions, namespace
isolation, and metadata pre-filtering before top-k slicing. Zero external DBs
or API keys required.
"""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


TOKEN_RE = re.compile(r"[a-z0-9]+")


def embed_text(text: str, dim: int = 48) -> list[float]:
    """Deterministic unit-normalized feature-hash embedding."""
    vec = [0.0] * dim
    for tok in TOKEN_RE.findall(text.lower()):
        digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        bucket = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[bucket] += sign
    norm = math.sqrt(sum(v * v for v in vec))
    return [0.0] * dim if norm == 0.0 else [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


@dataclass(frozen=True)
class VectorRecord:
    """Stored chunk record pairing vector, text, and provenance metadata."""

    record_id: str
    vector: list[float]
    text: str
    metadata: dict[str, object]


class InMemoryVectorDB:
    """Minimal multi-namespace vector store enforcing dimension & pre-filter rules."""

    def __init__(self, expected_dim: int = 48) -> None:
        self.expected_dim = expected_dim
        self._namespaces: dict[str, dict[str, VectorRecord]] = {}

    def upsert(self, namespace: str, records: list[VectorRecord]) -> int:
        ns = self._namespaces.setdefault(namespace, {})
        for rec in records:
            if len(rec.vector) != self.expected_dim:
                raise ValueError(
                    f"Dimension mismatch for {rec.record_id}: "
                    f"expected {self.expected_dim}, got {len(rec.vector)}"
                )
            ns[rec.record_id] = rec
        return len(records)

    def delete(self, namespace: str, record_ids: list[str]) -> int:
        ns = self._namespaces.get(namespace, {})
        removed = 0
        for rid in record_ids:
            if rid in ns:
                del ns[rid]
                removed += 1
        return removed

    def pre_filter(self, namespace: str, filters: dict[str, object]) -> list[VectorRecord]:
        ns = self._namespaces.get(namespace, {})
        if not filters:
            return list(ns.values())
        return [
            rec
            for rec in ns.values()
            if all(rec.metadata.get(k) == v for k, v in filters.items())
        ]

    def count(self, namespace: str) -> int:
        return len(self._namespaces.get(namespace, {}))


class VectorDBState(TypedDict):
    """State contract for upsert, delete, and pre-filtered query operations."""

    operation: Literal["upsert", "delete", "query"]
    namespace: str
    records: list[VectorRecord]
    delete_ids: list[str]
    query: str
    filters: dict[str, object]
    top_k: int
    min_score: float
    candidates: list[VectorRecord]
    hits: list[dict[str, object]]
    affected: int


def build_vectordb_graph(db: InMemoryVectorDB):
    """Compile a StateGraph managing vector DB lifecycle and pre-filtered search."""

    def route_op(state: VectorDBState) -> Literal["upsert", "delete", "pre_filter"]:
        return state["operation"]

    def upsert_node(state: VectorDBState) -> dict[str, object]:
        count = db.upsert(state["namespace"], state["records"])
        return {"affected": count}

    def delete_node(state: VectorDBState) -> dict[str, object]:
        removed = db.delete(state["namespace"], state["delete_ids"])
        return {"affected": removed}

    def pre_filter_node(state: VectorDBState) -> dict[str, object]:
        candidates = db.pre_filter(state["namespace"], state["filters"])
        return {"candidates": candidates}

    def rank_top_k_node(state: VectorDBState) -> dict[str, object]:
        q_vec = embed_text(state["query"], dim=db.expected_dim)
        scored: list[dict[str, object]] = []
        for rec in state["candidates"]:
            score = cosine(q_vec, rec.vector)
            if score >= state["min_score"]:
                scored.append(
                    {
                        "record_id": rec.record_id,
                        "text": rec.text,
                        "metadata": rec.metadata,
                        "score": round(score, 4),
                    }
                )
        scored.sort(key=lambda item: float(item["score"]), reverse=True)
        return {"hits": scored[: state["top_k"]]}

    graph = StateGraph(VectorDBState)
    graph.add_node("upsert", upsert_node)
    graph.add_node("delete", delete_node)
    graph.add_node("pre_filter", pre_filter_node)
    graph.add_node("rank_top_k", rank_top_k_node)

    graph.add_conditional_edges(
        START,
        route_op,
        {"upsert": "upsert", "delete": "delete", "pre_filter": "pre_filter"},
    )
    graph.add_edge("upsert", END)
    graph.add_edge("delete", END)
    graph.add_edge("pre_filter", "rank_top_k")
    graph.add_edge("rank_top_k", END)

    return graph.compile()


def _base_state(**overrides: object) -> VectorDBState:
    state: dict[str, object] = {
        "operation": "query",
        "namespace": "acme",
        "records": [],
        "delete_ids": [],
        "query": "",
        "filters": {},
        "top_k": 2,
        "min_score": 0.05,
        "candidates": [],
        "hits": [],
        "affected": 0,
    }
    state.update(overrides)
    return state  # type: ignore[return-value]


def main() -> None:
    """Test idempotency, namespace isolation, pre-filtering, and deletes."""
    db = InMemoryVectorDB(expected_dim=48)
    app = build_vectordb_graph(db)

    acme_docs = [
        VectorRecord(
            record_id="sec-1",
            vector=embed_text("Rotate API keys every 90 days for security compliance."),
            text="Rotate API keys every 90 days for security compliance.",
            metadata={"category": "security", "year": 2025},
        ),
        VectorRecord(
            record_id="ops-1",
            vector=embed_text("Rotate standby database replicas during maintenance windows."),
            text="Rotate standby database replicas during maintenance windows.",
            metadata={"category": "ops", "year": 2024},
        ),
        VectorRecord(
            record_id="sec-2",
            vector=embed_text("Enforce MFA and SSO for production security access."),
            text="Enforce MFA and SSO for production security access.",
            metadata={"category": "security", "year": 2026},
        ),
    ]
    beta_docs = [
        VectorRecord(
            record_id="beta-1",
            vector=embed_text("Rotate beta tenant API keys via the admin console."),
            text="Rotate beta tenant API keys via the admin console.",
            metadata={"category": "security", "year": 2026},
        )
    ]

    # Idempotent double upsert on acme + separate namespace beta.
    app.invoke(_base_state(operation="upsert", namespace="acme", records=acme_docs))
    app.invoke(_base_state(operation="upsert", namespace="acme", records=acme_docs))
    app.invoke(_base_state(operation="upsert", namespace="beta", records=beta_docs))
    print(f"After upsert (twice): acme count={db.count('acme')}, beta count={db.count('beta')}")

    acme_sec: VectorDBState = app.invoke(
        _base_state(
            operation="query",
            namespace="acme",
            query="How often should we rotate API keys?",
            filters={"category": "security"},
            top_k=2,
        )
    )
    beta_res: VectorDBState = app.invoke(
        _base_state(
            operation="query",
            namespace="beta",
            query="How often should we rotate API keys?",
            top_k=2,
        )
    )

    print("Filtered query (acme, category=security):", [(h["record_id"], h["score"]) for h in acme_sec["hits"]])
    print("Namespace query (beta):", [(h["record_id"], h["score"]) for h in beta_res["hits"]])

    del_res: VectorDBState = app.invoke(
        _base_state(operation="delete", namespace="acme", delete_ids=["ops-1"])
    )
    print(f"After delete ['ops-1']: deleted={del_res['affected']}, acme count={db.count('acme')}")

    assert db.count("acme") == 2
    assert db.count("beta") == 1
    assert del_res["affected"] == 1
    assert acme_sec["hits"][0]["record_id"] == "sec-1"
    assert all(h["metadata"]["category"] == "security" for h in acme_sec["hits"])  # type: ignore[index]
    assert [h["record_id"] for h in beta_res["hits"]] == ["beta-1"]
    print("\nAll assertions passed!")


if __name__ == "__main__":
    main()

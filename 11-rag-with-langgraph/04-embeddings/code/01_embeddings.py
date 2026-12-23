"""Offline Embeddings, Caching & Similarity Metrics with LangGraph (>=1.0.0).

Demonstrates a cached embedding StateGraph:
    START -> check_cache -> (embed_misses | skip_embed) -> score_similarity -> END

Uses deterministic feature-hashed dense vectors (word + char 3-gram features)
with L2 normalization, requiring zero API keys, zero network, and zero ML libs.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


TOKEN_RE = re.compile(r"[a-z0-9]+")


def text_digest(text: str) -> str:
    """Short deterministic SHA-256 fingerprint for cache keys."""
    return hashlib.sha256(" ".join(text.lower().split()).encode("utf-8")).hexdigest()[:16]


def l2_normalize(vec: list[float]) -> list[float]:
    """Scale vector to unit L2 norm (returns zeros if norm is zero)."""
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        return [0.0 for _ in vec]
    return [v / norm for v in vec]


def dot_product(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def cosine_similarity(a: list[float], b: list[float]) -> float:
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot_product(a, b) / (na * nb)


def l2_distance(a: list[float], b: list[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


class DeterministicHashEmbedder:
    """Offline feature-hashing embedder projecting words & char trigrams into R^dim."""

    def __init__(self, model_id: str = "hash-ngram-v1", dim: int = 64) -> None:
        self.model_id = model_id
        self.dim = dim

    def _features(self, text: str) -> list[str]:
        tokens = TOKEN_RE.findall(text.lower())
        feats: list[str] = [f"w:{t}" for t in tokens]
        for tok in tokens:
            padded = f"<{tok}>"
            for i in range(max(0, len(padded) - 2)):
                feats.append(f"c:{padded[i : i + 3]}")
        return feats

    def embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for feat in self._features(text):
            digest = hashlib.blake2b(f"{self.model_id}:{feat}".encode("utf-8"), digest_size=8).digest()
            bucket = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            weight = 2.0 if feat.startswith("w:") else 1.0
            vec[bucket] += sign * weight
        return l2_normalize(vec)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_one(t) for t in texts]


class EmbeddingState(TypedDict):
    """State passed across the cached embedding & similarity graph."""

    model_id: str
    query: str
    documents: list[dict[str, str]]
    cache: dict[str, list[float]]
    cache_hits: int
    cache_misses: int
    missing_items: list[tuple[str, str]]
    doc_vectors: dict[str, list[float]]
    query_vector: list[float]
    rankings: list[dict[str, object]]


CORPUS: list[dict[str, str]] = [
    {
        "doc_id": "chunk-rollback",
        "text": "Rolling back a broken deployment restores the previous healthy container image.",
    },
    {
        "doc_id": "chunk-caching",
        "text": "Caching embeddings keyed by model id and content hash eliminates repeat compute.",
    },
    {
        "doc_id": "chunk-hybrid",
        "text": "Hybrid search fuses dense semantic vectors with sparse BM25 lexical scores.",
    },
    {
        "doc_id": "chunk-chunking",
        "text": "Recursive chunking splits along paragraphs and sentences with 15 percent overlap.",
    },
]


def build_embedding_graph(embedder: DeterministicHashEmbedder):
    """Compile a LangGraph workflow with versioned embedding cache lookup."""

    def make_key(model_id: str, text: str) -> str:
        return f"{model_id}:{text_digest(text)}"

    def check_cache_node(state: EmbeddingState) -> dict[str, object]:
        cache = dict(state["cache"])
        doc_vectors: dict[str, list[float]] = {}
        missing: list[tuple[str, str]] = []
        hits = 0

        for doc in state["documents"]:
            key = make_key(state["model_id"], doc["text"])
            if key in cache:
                doc_vectors[doc["doc_id"]] = cache[key]
                hits += 1
            else:
                missing.append((doc["doc_id"], doc["text"]))

        return {
            "cache": cache,
            "doc_vectors": doc_vectors,
            "missing_items": missing,
            "cache_hits": hits,
            "cache_misses": len(missing),
        }

    def route_misses(state: EmbeddingState) -> Literal["embed_misses", "score_similarity"]:
        return "embed_misses" if state["missing_items"] else "score_similarity"

    def embed_misses_node(state: EmbeddingState) -> dict[str, object]:
        cache = dict(state["cache"])
        doc_vectors = dict(state["doc_vectors"])
        texts = [text for _, text in state["missing_items"]]
        vectors = embedder.embed_batch(texts)

        for (doc_id, text), vec in zip(state["missing_items"], vectors):
            cache[make_key(state["model_id"], text)] = vec
            doc_vectors[doc_id] = vec

        return {"cache": cache, "doc_vectors": doc_vectors, "missing_items": []}

    def score_similarity_node(state: EmbeddingState) -> dict[str, object]:
        cache = dict(state["cache"])
        q_key = make_key(state["model_id"], state["query"])
        if q_key in cache:
            q_vec = cache[q_key]
        else:
            q_vec = embedder.embed_one(state["query"])
            cache[q_key] = q_vec

        rankings: list[dict[str, object]] = []
        for doc in state["documents"]:
            d_vec = state["doc_vectors"][doc["doc_id"]]
            cos = cosine_similarity(q_vec, d_vec)
            dot = dot_product(q_vec, d_vec)
            dist = l2_distance(q_vec, d_vec)
            rankings.append(
                {
                    "doc_id": doc["doc_id"],
                    "cosine": round(cos, 6),
                    "dot": round(dot, 6),
                    "l2_dist": round(dist, 6),
                }
            )

        rankings.sort(key=lambda item: float(item["cosine"]), reverse=True)
        return {"cache": cache, "query_vector": q_vec, "rankings": rankings}

    graph = StateGraph(EmbeddingState)
    graph.add_node("check_cache", check_cache_node)
    graph.add_node("embed_misses", embed_misses_node)
    graph.add_node("score_similarity", score_similarity_node)

    graph.add_edge(START, "check_cache")
    graph.add_conditional_edges(
        "check_cache",
        route_misses,
        {"embed_misses": "embed_misses", "score_similarity": "score_similarity"},
    )
    graph.add_edge("embed_misses", "score_similarity")
    graph.add_edge("score_similarity", END)

    return graph.compile()


def main() -> None:
    """Verify caching hits, unit-vector metric equivalence, and top-match ranking."""
    embedder = DeterministicHashEmbedder(model_id="hash-ngram-v1", dim=64)
    app = build_embedding_graph(embedder)
    shared_cache: dict[str, list[float]] = {}
    query = "How do I roll back a broken deployment image?"

    run1: EmbeddingState = app.invoke(
        {
            "model_id": embedder.model_id,
            "query": query,
            "documents": CORPUS,
            "cache": shared_cache,
            "cache_hits": 0,
            "cache_misses": 0,
            "missing_items": [],
            "doc_vectors": {},
            "query_vector": [],
            "rankings": [],
        }
    )
    shared_cache = run1["cache"]

    run2: EmbeddingState = app.invoke(
        {
            "model_id": embedder.model_id,
            "query": query,
            "documents": CORPUS,
            "cache": shared_cache,
            "cache_hits": 0,
            "cache_misses": 0,
            "missing_items": [],
            "doc_vectors": {},
            "query_vector": [],
            "rankings": [],
        }
    )

    print(f"Run 1: hits={run1['cache_hits']}, misses={run1['cache_misses']}")
    for rank, row in enumerate(run1["rankings"], start=1):
        print(
            f"  {rank}. {row['doc_id']:<15} | cosine={row['cosine']:.4f} "
            f"| dot={row['dot']:.4f} | l2_dist={row['l2_dist']:.4f}"
        )
    print(f"Run 2: hits={run2['cache_hits']}, misses={run2['cache_misses']} (cached)")

    assert run1["cache_hits"] == 0 and run1["cache_misses"] == len(CORPUS)
    assert run2["cache_hits"] == len(CORPUS) and run2["cache_misses"] == 0
    assert run1["rankings"][0]["doc_id"] == "chunk-rollback"
    assert run1["rankings"] == run2["rankings"]
    for row in run1["rankings"]:
        cos = float(row["cosine"])
        dot = float(row["dot"])
        dist = float(row["l2_dist"])
        assert abs(cos - dot) < 1e-5
        assert abs(dist * dist - (2.0 - 2.0 * cos)) < 1e-4
    print("\nAll assertions passed!")


if __name__ == "__main__":
    main()

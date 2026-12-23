"""Offline Hybrid Retrieval Workflow (BM25 + Dense + RRF + MMR) with LangGraph (>=1.0.0).

Demonstrates parallel fan-out / fan-in inside a LangGraph StateGraph:
    START -> prepare_query -> (bm25_retrieve || dense_retrieve)
          -> rrf_fuse -> rerank_mmr -> END

Zero API keys, zero network, and zero heavy vector-DB installs required.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


TOKEN_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass(frozen=True)
class Passage:
    doc_id: str
    text: str


CORPUS: list[Passage] = [
    Passage(
        doc_id="err-429-doc",
        text="Error ERR-429 indicates API rate limit exceeded. Apply exponential backoff with jitter before retrying.",
    ),
    Passage(
        doc_id="err-429-dup",
        text="Error ERR-429 means API rate limit exceeded. Use exponential backoff with jitter when retrying requests.",
    ),
    Passage(
        doc_id="retry-guide",
        text="Circuit breakers and bounded retry budgets prevent cascading outages when upstream services throttle traffic.",
    ),
    Passage(
        doc_id="auth-tokens",
        text="Rotate short-lived OAuth access tokens and verify JWT audience claims on every API gateway request.",
    ),
    Passage(
        doc_id="timeout-doc",
        text="Set explicit connect and read timeouts on HTTP clients so hung sockets never exhaust worker threads.",
    ),
]


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def embed_dense(text: str, dim: int = 64) -> list[float]:
    """Deterministic unit-normalized dense hash vector (word + char trigrams)."""
    vec = [0.0] * dim
    tokens = tokenize(text)
    feats = [f"w:{t}" for t in tokens]
    for tok in tokens:
        padded = f"<{tok}>"
        for i in range(max(0, len(padded) - 2)):
            feats.append(f"c:{padded[i : i + 3]}")
    for feat in feats:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        bucket = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[bucket] += sign * (2.0 if feat.startswith("w:") else 1.0)
    norm = math.sqrt(sum(v * v for v in vec))
    return [0.0] * dim if norm == 0.0 else [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class BM25Index:
    """Compact pure-Python BM25 lexical index."""

    def __init__(self, passages: list[Passage], k1: float = 1.5, b: float = 0.75) -> None:
        self.passages = passages
        self.k1 = k1
        self.b = b
        self.doc_tokens = [tokenize(p.text) for p in passages]
        self.doc_lens = [len(t) for t in self.doc_tokens]
        self.avg_dl = sum(self.doc_lens) / len(passages) if passages else 1.0
        self.term_freqs = [Counter(t) for t in self.doc_tokens]

        df: Counter[str] = Counter()
        for tokens in self.doc_tokens:
            for term in set(tokens):
                df[term] += 1
        n = len(passages)
        self.idf = {
            term: math.log((n - freq + 0.5) / (freq + 0.5) + 1.0)
            for term, freq in df.items()
        }

    def search(self, query: str, top_k: int = 4) -> list[tuple[str, float]]:
        q_terms = tokenize(query)
        scored: list[tuple[str, float]] = []
        for p, tf_map, dl in zip(self.passages, self.term_freqs, self.doc_lens):
            score = 0.0
            for term in q_terms:
                tf = tf_map.get(term, 0)
                if tf == 0:
                    continue
                idf = self.idf.get(term, 0.0)
                denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / self.avg_dl))
                score += idf * (tf * (self.k1 + 1.0)) / denom
            if score > 0.0:
                scored.append((p.doc_id, round(score, 4)))
        scored.sort(key=lambda item: (-item[1], item[0]))
        return scored[:top_k]


def reciprocal_rank_fusion(
    ranked_lists: list[list[str]],
    k: int = 60,
) -> list[tuple[str, float]]:
    """Merge multiple ranked doc_id lists using scale-free RRF."""
    scores: dict[str, float] = {}
    for ranked_ids in ranked_lists:
        for rank, doc_id in enumerate(ranked_ids, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(((d, round(s, 6)) for d, s in scores.items()), key=lambda x: (-x[1], x[0]))


def mmr_select(
    candidate_ids: list[str],
    doc_vectors: dict[str, list[float]],
    query_vec: list[float],
    rrf_scores: dict[str, float],
    top_k: int = 2,
    lambda_mult: float = 0.55,
) -> list[str]:
    """Greedy Maximal Marginal Relevance balancing relevance and novelty."""
    remaining = list(candidate_ids)
    selected: list[str] = []
    max_rrf = max(rrf_scores.values()) if rrf_scores else 1.0

    while remaining and len(selected) < top_k:
        best_id = ""
        best_score = float("-inf")
        for cid in remaining:
            rel = 0.5 * cosine(query_vec, doc_vectors[cid]) + 0.5 * (rrf_scores[cid] / max_rrf)
            if not selected:
                redundancy = 0.0
            else:
                redundancy = max(cosine(doc_vectors[cid], doc_vectors[sid]) for sid in selected)
            mmr = lambda_mult * rel - (1.0 - lambda_mult) * redundancy
            if mmr > best_score:
                best_score = mmr
                best_id = cid
        selected.append(best_id)
        remaining.remove(best_id)
    return selected


class RetrievalState(TypedDict):
    """Typed state with distinct keys for parallel fan-out branches."""

    query: str
    clean_query: str
    bm25_hits: list[tuple[str, float]]
    dense_hits: list[tuple[str, float]]
    fused_hits: list[tuple[str, float]]
    final_ids: list[str]


def build_hybrid_retrieval_graph(passages: list[Passage]):
    """Compile parallel BM25 + dense -> RRF -> MMR LangGraph workflow."""
    bm25_index = BM25Index(passages)
    doc_vectors = {p.doc_id: embed_dense(p.text) for p in passages}

    def prepare_query_node(state: RetrievalState) -> dict[str, object]:
        return {"clean_query": " ".join(state["query"].strip().split())}

    def bm25_retrieve_node(state: RetrievalState) -> dict[str, object]:
        return {"bm25_hits": bm25_index.search(state["clean_query"], top_k=4)}

    def dense_retrieve_node(state: RetrievalState) -> dict[str, object]:
        q_vec = embed_dense(state["clean_query"])
        scored = [
            (p.doc_id, round(cosine(q_vec, doc_vectors[p.doc_id]), 4))
            for p in passages
        ]
        scored.sort(key=lambda item: (-item[1], item[0]))
        return {"dense_hits": scored[:4]}

    def rrf_fuse_node(state: RetrievalState) -> dict[str, object]:
        bm25_ids = [doc_id for doc_id, _ in state["bm25_hits"]]
        dense_ids = [doc_id for doc_id, _ in state["dense_hits"]]
        return {"fused_hits": reciprocal_rank_fusion([bm25_ids, dense_ids], k=60)}

    def rerank_mmr_node(state: RetrievalState) -> dict[str, object]:
        q_vec = embed_dense(state["clean_query"])
        cand_ids = [doc_id for doc_id, _ in state["fused_hits"]]
        rrf_map = dict(state["fused_hits"])
        chosen = mmr_select(
            candidate_ids=cand_ids,
            doc_vectors=doc_vectors,
            query_vec=q_vec,
            rrf_scores=rrf_map,
            top_k=2,
            lambda_mult=0.55,
        )
        return {"final_ids": chosen}

    graph = StateGraph(RetrievalState)
    graph.add_node("prepare_query", prepare_query_node)
    graph.add_node("bm25_retrieve", bm25_retrieve_node)
    graph.add_node("dense_retrieve", dense_retrieve_node)
    graph.add_node("rrf_fuse", rrf_fuse_node)
    graph.add_node("rerank_mmr", rerank_mmr_node)

    graph.add_edge(START, "prepare_query")
    # Parallel fan-out to lexical and semantic retrievers.
    graph.add_edge("prepare_query", "bm25_retrieve")
    graph.add_edge("prepare_query", "dense_retrieve")
    # Fan-in to Reciprocal Rank Fusion, then MMR diversity reranking.
    graph.add_edge("bm25_retrieve", "rrf_fuse")
    graph.add_edge("dense_retrieve", "rrf_fuse")
    graph.add_edge("rrf_fuse", "rerank_mmr")
    graph.add_edge("rerank_mmr", END)

    return graph.compile()


def main() -> None:
    """Verify hybrid BM25+dense fusion and MMR duplicate suppression."""
    app = build_hybrid_retrieval_graph(CORPUS)
    query = "ERR-429 rate limit retry backoff policy"
    result: RetrievalState = app.invoke(
        {
            "query": query,
            "clean_query": "",
            "bm25_hits": [],
            "dense_hits": [],
            "fused_hits": [],
            "final_ids": [],
        }
    )

    print(f"Query:      {query}")
    print(f"BM25 hits:  {result['bm25_hits']}")
    print(f"Dense hits: {result['dense_hits']}")
    print(f"RRF fused:  {result['fused_hits']}")
    print(f"MMR final:  {result['final_ids']}")

    assert len(result["final_ids"]) == 2
    assert "err-429-doc" in result["final_ids"]
    # Ensure near-duplicate err-429-dup was not picked alongside err-429-doc.
    assert not (
        "err-429-doc" in result["final_ids"] and "err-429-dup" in result["final_ids"]
    )
    assert result["fused_hits"][0][1] >= result["fused_hits"][1][1]
    print("\nAll assertions passed!")


if __name__ == "__main__":
    main()

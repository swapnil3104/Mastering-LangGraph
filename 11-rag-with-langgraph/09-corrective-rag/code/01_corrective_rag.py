"""Offline Corrective RAG (CRAG) with LangGraph (>=1.0.0).

Implements the CRAG workflow (arXiv:2401.15884) with three-way relevance triage
(correct / ambiguous / incorrect), decompose-then-recompose strip refinement,
query rewriting, and simulated web fallback:
    START -> retrieve -> evaluate_docs
          -> (correct: refine_knowledge -> generate)
          -> (ambiguous: refine_knowledge -> rewrite_and_web -> generate)
          -> (incorrect: rewrite_and_web -> generate)

Zero API keys, zero network access, and zero external dependencies beyond langgraph.
"""

from __future__ import annotations

import re
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


Verdict = Literal["correct", "ambiguous", "incorrect"]
TOKEN_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = {
    "the", "a", "an", "is", "are", "how", "does", "do", "what", "why",
    "in", "of", "to", "for", "on", "and", "with", "that", "it",
}

INTERNAL_KB: list[dict[str, str]] = [
    {
        "doc_id": "kb-hnsw",
        "text": (
            "HNSW builds a multi-layer proximity graph for fast approximate nearest neighbor search. "
            "The office cafeteria serves pasta on Tuesdays. "
            "Tuning ef_search trades query latency against recall."
        ),
    },
    {
        "doc_id": "kb-crag",
        "text": (
            "Corrective RAG evaluates retrieved documents before generation to detect noise. "
            "Annual performance reviews happen each December."
        ),
    },
    {
        "doc_id": "kb-parking",
        "text": "Badge holders may park in Garage B after 6 PM on weekdays.",
    },
]

WEB_INDEX: list[dict[str, str]] = [
    {
        "doc_id": "web-crag",
        "text": (
            "In CRAG (arXiv:2401.15884), ambiguous retrievals trigger knowledge refinement "
            "combined with web search fallback and query rewriting."
        ),
    },
    {
        "doc_id": "web-raft",
        "text": (
            "Raft consensus replicates a fault-tolerant state machine log across distributed "
            "nodes using leader election and heartbeats."
        ),
    },
]


def content_tokens(text: str) -> set[str]:
    return set(TOKEN_RE.findall(text.lower())) - STOPWORDS


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def overlap_score(query: str, text: str) -> float:
    q = content_tokens(query)
    if not q:
        return 0.0
    d = content_tokens(text)
    return len(q & d) / len(q)


class CRAGState(TypedDict):
    """State passed across CRAG evaluation, refinement, and web-fallback nodes."""

    question: str
    retrieved_docs: list[dict[str, object]]
    kept_docs: list[dict[str, object]]
    verdict: Verdict
    web_query: str
    web_used: bool
    refined_strips: list[dict[str, str]]
    citations: list[str]
    answer: str


def build_crag_graph(tau_high: float = 0.70, tau_low: float = 0.35):
    """Compile the offline CRAG StateGraph."""

    def retrieve_node(state: CRAGState) -> dict[str, object]:
        scored: list[dict[str, object]] = []
        for doc in INTERNAL_KB:
            score = overlap_score(state["question"], doc["text"])
            if score > 0.0:
                scored.append({**doc, "score": round(score, 3)})
        scored.sort(key=lambda item: float(item["score"]), reverse=True)
        return {"retrieved_docs": scored[:2]}

    def evaluate_docs_node(state: CRAGState) -> dict[str, object]:
        docs = state["retrieved_docs"]
        if not docs:
            return {"kept_docs": [], "verdict": "incorrect"}

        best_score = max(float(d["score"]) for d in docs)
        if best_score >= tau_high:
            verdict: Verdict = "correct"
            kept = [d for d in docs if float(d["score"]) >= tau_low]
        elif best_score >= tau_low:
            verdict = "ambiguous"
            kept = [d for d in docs if float(d["score"]) >= tau_low]
        else:
            verdict = "incorrect"
            kept = []

        return {"kept_docs": kept, "verdict": verdict}

    def route_after_eval(state: CRAGState) -> Literal["refine_only", "refine_then_web", "web_only"]:
        if state["verdict"] == "correct":
            return "refine_only"
        if state["verdict"] == "ambiguous":
            return "refine_then_web"
        return "web_only"

    def refine_knowledge_node(state: CRAGState) -> dict[str, object]:
        # Decompose-then-recompose: keep only sentences relevant to the question.
        strips: list[dict[str, str]] = []
        for doc in state["kept_docs"]:
            for sentence in split_sentences(str(doc["text"])):
                if overlap_score(state["question"], sentence) >= 0.30:
                    strips.append({"doc_id": str(doc["doc_id"]), "text": sentence})
        return {"refined_strips": strips}

    def rewrite_and_web_node(state: CRAGState) -> dict[str, object]:
        # Strip stopwords to produce a concise search-engine query.
        keywords = sorted(content_tokens(state["question"]))
        web_query = " ".join(keywords)

        strips = list(state["refined_strips"])
        for doc in WEB_INDEX:
            if overlap_score(web_query, doc["text"]) >= 0.30:
                for sentence in split_sentences(doc["text"]):
                    if overlap_score(web_query, sentence) >= 0.30:
                        strips.append({"doc_id": doc["doc_id"], "text": sentence})

        return {
            "web_query": web_query,
            "web_used": True,
            "refined_strips": strips,
        }

    def generate_node(state: CRAGState) -> dict[str, object]:
        if not state["refined_strips"]:
            return {
                "citations": [],
                "answer": "Insufficient verified evidence found internally or via web fallback.",
            }
        seen_ids: list[str] = []
        parts: list[str] = []
        for strip in state["refined_strips"]:
            did = strip["doc_id"]
            if did not in seen_ids:
                seen_ids.append(did)
            parts.append(f"{strip['text']} [{did}]")
        return {"citations": seen_ids, "answer": " ".join(parts)}

    graph = StateGraph(CRAGState)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("evaluate_docs", evaluate_docs_node)
    graph.add_node("refine_only", refine_knowledge_node)
    graph.add_node("refine_then_web", refine_knowledge_node)
    graph.add_node("rewrite_and_web", rewrite_and_web_node)
    graph.add_node("generate", generate_node)

    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "evaluate_docs")
    graph.add_conditional_edges(
        "evaluate_docs",
        route_after_eval,
        {
            "refine_only": "refine_only",
            "refine_then_web": "refine_then_web",
            "web_only": "rewrite_and_web",
        },
    )
    graph.add_edge("refine_only", "generate")
    graph.add_edge("refine_then_web", "rewrite_and_web")
    graph.add_edge("rewrite_and_web", "generate")
    graph.add_edge("generate", END)

    return graph.compile()


def main() -> None:
    """Exercise correct, ambiguous, and incorrect CRAG paths and assert invariants."""
    app = build_crag_graph(tau_high=0.70, tau_low=0.35)
    cases = [
        ("correct", "How does HNSW proximity graph search trade latency and recall?"),
        ("ambiguous", "How does CRAG handle ambiguous retrievals with web search?"),
        ("incorrect", "How does Raft consensus handle leader election?"),
    ]

    results: dict[str, CRAGState] = {}
    for label, question in cases:
        res: CRAGState = app.invoke(
            {
                "question": question,
                "retrieved_docs": [],
                "kept_docs": [],
                "verdict": "incorrect",
                "web_query": "",
                "web_used": False,
                "refined_strips": [],
                "citations": [],
                "answer": "",
            }
        )
        results[label] = res
        print(
            f"[{label:<9}] verdict={res['verdict']:<9} | web_used={str(res['web_used']):<5} "
            f"| strips={len(res['refined_strips'])} | citations={res['citations']}"
        )
        print(f"            answer: {res['answer']}\n")

    assert results["correct"]["verdict"] == "correct"
    assert results["correct"]["web_used"] is False
    assert "cafeteria" not in results["correct"]["answer"].lower()
    assert results["correct"]["citations"] == ["kb-hnsw"]

    assert results["ambiguous"]["verdict"] == "ambiguous"
    assert results["ambiguous"]["web_used"] is True
    assert "kb-crag" in results["ambiguous"]["citations"]
    assert "web-crag" in results["ambiguous"]["citations"]
    assert "december" not in results["ambiguous"]["answer"].lower()

    assert results["incorrect"]["verdict"] == "incorrect"
    assert results["incorrect"]["web_used"] is True
    assert results["incorrect"]["citations"] == ["web-raft"]
    print("All assertions passed!")


if __name__ == "__main__":
    main()

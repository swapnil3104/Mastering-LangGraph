"""Offline Adaptive RAG Query Routing with LangGraph (>=1.0.0).

Routes each incoming query dynamically based on intent, exact-code patterns,
and freshness cues:
    START -> classify_query -> (direct | keyword | vector | web)
    keyword / vector -> check_local -> (synthesize | web -> synthesize)

Zero API keys, zero network access, and zero external dependencies beyond langgraph.
"""

from __future__ import annotations

import re
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


Route = Literal["direct", "keyword", "vectorstore", "web_search"]
TOKEN_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
CODE_RE = re.compile(r"\berr-\d+\b", re.IGNORECASE)
FRESH_CUES = {"latest", "today", "news", "release", "2026", "current"}
DIRECT_CUES = {"hello", "hi", "hey", "thanks"}

KEYWORD_DOCS: dict[str, dict[str, str]] = {
    "err-503": {
        "doc_id": "kw-err-503",
        "text": "ERR-503 means the upstream service is temporarily unavailable; retry with backoff.",
    },
    "err-404": {
        "doc_id": "kw-err-404",
        "text": "ERR-404 indicates the requested resource identifier does not exist in this tenant.",
    },
}

VECTOR_DOCS: list[dict[str, str]] = [
    {
        "doc_id": "vec-deploy",
        "text": "Blue-green deployment swaps traffic atomically after staging smoke tests pass.",
    },
    {
        "doc_id": "vec-security",
        "text": "All internal API keys must rotate every 90 days and require least-privilege scopes.",
    },
]

WEB_DOCS: list[dict[str, str]] = [
    {
        "doc_id": "web-release-2026",
        "text": "The latest 2026 platform release introduces faster streaming checkpoints and trace filters.",
    },
    {
        "doc_id": "web-weather-note",
        "text": "External reference: standard sea-level atmospheric pressure averages 1013.25 hPa.",
    },
]


def tokenize(text: str) -> set[str]:
    return set(TOKEN_RE.findall(text.lower()))


class AdaptiveRAGState(TypedDict):
    """Typed state carrying routing decision, fallback flags, and grounded answer."""

    question: str
    route: Route
    route_reason: str
    documents: list[dict[str, str]]
    source_used: str
    fallback_triggered: bool
    answer: str


def build_adaptive_rag_graph():
    """Compile an Adaptive RAG StateGraph with safe local-miss web fallback."""

    def classify_query_node(state: AdaptiveRAGState) -> dict[str, object]:
        q = state["question"]
        q_lower = q.lower()
        tokens = tokenize(q)

        if tokens and tokens.issubset(DIRECT_CUES):
            return {"route": "direct", "route_reason": "greeting_no_retrieval"}
        if CODE_RE.search(q):
            return {"route": "keyword", "route_reason": "exact_error_code_detected"}
        if tokens & FRESH_CUES:
            return {"route": "web_search", "route_reason": "freshness_keyword_detected"}
        if "atmospheric pressure" in q_lower:
            # Simulates a query routed to vectorstore that misses locally and falls back.
            return {"route": "vectorstore", "route_reason": "general_factual_query"}
        return {"route": "vectorstore", "route_reason": "internal_knowledge_default"}

    def route_primary(state: AdaptiveRAGState) -> Route:
        return state["route"]

    def direct_answer_node(state: AdaptiveRAGState) -> dict[str, object]:
        del state
        return {
            "source_used": "none",
            "answer": "Hi! Ask about error codes (ERR-503), internal policies, or latest releases.",
        }

    def keyword_lookup_node(state: AdaptiveRAGState) -> dict[str, object]:
        matches: list[dict[str, str]] = []
        for code in CODE_RE.findall(state["question"]):
            doc = KEYWORD_DOCS.get(code.lower())
            if doc:
                matches.append(doc)
        return {"documents": matches, "source_used": "keyword"}

    def vector_retrieve_node(state: AdaptiveRAGState) -> dict[str, object]:
        q_tokens = tokenize(state["question"]) - {"how", "does", "what", "is", "the", "a", "work", "our"}
        hits: list[tuple[int, dict[str, str]]] = []
        for doc in VECTOR_DOCS:
            overlap = len(q_tokens & tokenize(doc["text"]))
            if overlap >= 1:
                hits.append((overlap, doc))
        hits.sort(key=lambda item: item[0], reverse=True)
        return {"documents": [doc for _, doc in hits[:2]], "source_used": "vector"}

    def check_local_evidence(state: AdaptiveRAGState) -> Literal["synthesize", "web_fallback"]:
        return "synthesize" if state["documents"] else "web_fallback"

    def web_search_node(state: AdaptiveRAGState) -> dict[str, object]:
        q_tokens = tokenize(state["question"]) - {"what", "is", "the", "in", "a", "of", "was"}
        hits: list[tuple[int, dict[str, str]]] = []
        for doc in WEB_DOCS:
            overlap = len(q_tokens & tokenize(doc["text"]))
            if overlap >= 1:
                hits.append((overlap, doc))
        hits.sort(key=lambda item: item[0], reverse=True)
        fallback = state["route"] != "web_search"
        return {
            "documents": [doc for _, doc in hits[:2]],
            "source_used": "web",
            "fallback_triggered": fallback,
        }

    def synthesize_node(state: AdaptiveRAGState) -> dict[str, object]:
        if not state["documents"]:
            return {"answer": "No supporting documents found on either local or web sources."}
        parts = [f"{doc['text']} [{doc['doc_id']}]" for doc in state["documents"]]
        return {"answer": " ".join(parts)}

    graph = StateGraph(AdaptiveRAGState)
    graph.add_node("classify_query", classify_query_node)
    graph.add_node("direct_answer", direct_answer_node)
    graph.add_node("keyword_lookup", keyword_lookup_node)
    graph.add_node("vector_retrieve", vector_retrieve_node)
    graph.add_node("web_search", web_search_node)
    graph.add_node("synthesize", synthesize_node)

    graph.add_edge(START, "classify_query")
    graph.add_conditional_edges(
        "classify_query",
        route_primary,
        {
            "direct": "direct_answer",
            "keyword": "keyword_lookup",
            "vectorstore": "vector_retrieve",
            "web_search": "web_search",
        },
    )
    graph.add_edge("direct_answer", END)
    graph.add_conditional_edges(
        "keyword_lookup",
        check_local_evidence,
        {"synthesize": "synthesize", "web_fallback": "web_search"},
    )
    graph.add_conditional_edges(
        "vector_retrieve",
        check_local_evidence,
        {"synthesize": "synthesize", "web_fallback": "web_search"},
    )
    graph.add_edge("web_search", "synthesize")
    graph.add_edge("synthesize", END)

    return graph.compile()


def main() -> None:
    """Exercise every route plus local-miss fallback and assert outcomes."""
    app = build_adaptive_rag_graph()
    cases = [
        ("direct", "Hello"),
        ("keyword", "What does ERR-503 mean?"),
        ("vector", "How does blue-green deployment work?"),
        ("web", "What is in the latest 2026 release?"),
        ("fallback", "What is standard atmospheric pressure?"),
    ]

    results: dict[str, AdaptiveRAGState] = {}
    for label, question in cases:
        res: AdaptiveRAGState = app.invoke(
            {
                "question": question,
                "route": "vectorstore",
                "route_reason": "",
                "documents": [],
                "source_used": "",
                "fallback_triggered": False,
                "answer": "",
            }
        )
        results[label] = res
        doc_ids = [d["doc_id"] for d in res["documents"]]
        print(
            f"[{label:<8}] route={res['route']:<11} | source={res['source_used']:<7} "
            f"| fallback={str(res['fallback_triggered']):<5} | docs={doc_ids}"
        )

    assert results["direct"]["route"] == "direct"
    assert results["direct"]["source_used"] == "none"
    assert results["keyword"]["source_used"] == "keyword"
    assert results["keyword"]["documents"][0]["doc_id"] == "kw-err-503"
    assert results["vector"]["source_used"] == "vector"
    assert results["vector"]["documents"][0]["doc_id"] == "vec-deploy"
    assert results["web"]["route"] == "web_search"
    assert results["web"]["fallback_triggered"] is False
    assert results["fallback"]["route"] == "vectorstore"
    assert results["fallback"]["source_used"] == "web"
    assert results["fallback"]["fallback_triggered"] is True
    print("\nAll assertions passed!")


if __name__ == "__main__":
    main()

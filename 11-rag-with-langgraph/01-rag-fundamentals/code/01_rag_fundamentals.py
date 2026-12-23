"""Offline RAG Fundamentals with LangGraph (>=1.0.0).

Demonstrates a minimal, typed Retrieval-Augmented Generation (RAG) workflow:
    START -> retrieve -> augment -> (generate | abstain) -> END

Uses a deterministic, pure-Python TF-IDF cosine retriever and a grounded
template generator so it runs with zero API keys, zero network access, and
no heavy vector-database dependencies.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class KnowledgeDoc:
    """Immutable source document with provenance metadata."""

    doc_id: str
    title: str
    content: str
    source: str


SAMPLE_CORPUS: list[KnowledgeDoc] = [
    KnowledgeDoc(
        doc_id="lg-state",
        title="LangGraph State Schemas",
        content=(
            "LangGraph stores workflow data in a typed state schema such as TypedDict. "
            "Each node receives the current state and returns partial dict updates merged "
            "into the shared state by channel reducers."
        ),
        source="langgraph-docs",
    ),
    KnowledgeDoc(
        doc_id="lg-edges",
        title="Conditional Routing",
        content=(
            "Conditional edges inspect state keys after a node completes and choose the "
            "next node dynamically, enabling branching, retries, and abstention paths."
        ),
        source="langgraph-docs",
    ),
    KnowledgeDoc(
        doc_id="rag-grounding",
        title="Grounding and Citations",
        content=(
            "Grounded generation instructs the synthesizer to answer strictly from "
            "retrieved context passages and attach inline doc_id citations for auditing."
        ),
        source="rag-guide",
    ),
    KnowledgeDoc(
        doc_id="rag-indexing",
        title="Offline Indexing Pipeline",
        content=(
            "Offline indexing loads raw files, normalizes text, splits documents into "
            "chunks, builds vector representations, and persists metadata for fast lookup."
        ),
        source="rag-guide",
    ),
]


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenizer."""
    return TOKEN_RE.findall(text.lower())


class SimpleTFIDFRetriever:
    """Deterministic in-memory TF-IDF cosine similarity retriever."""

    def __init__(self, docs: list[KnowledgeDoc]) -> None:
        self.docs = docs
        num_docs = len(docs)
        doc_freq: Counter[str] = Counter()
        doc_tokens: list[list[str]] = []

        for doc in docs:
            tokens = tokenize(f"{doc.title} {doc.content}")
            doc_tokens.append(tokens)
            for term in set(tokens):
                doc_freq[term] += 1

        self.idf: dict[str, float] = {
            term: math.log((1 + num_docs) / (1 + df)) + 1.0
            for term, df in doc_freq.items()
        }
        self.doc_vectors = [self._vectorize(tokens) for tokens in doc_tokens]

    def _vectorize(self, tokens: list[str]) -> dict[str, float]:
        counts = Counter(tokens)
        weights = {
            term: (1.0 + math.log(tf)) * self.idf[term]
            for term, tf in counts.items()
            if term in self.idf
        }
        norm = math.sqrt(sum(v * v for v in weights.values()))
        if norm == 0.0:
            return {}
        return {term: v / norm for term, v in weights.items()}

    def search(
        self,
        query: str,
        top_k: int = 2,
        min_score: float = 0.12,
    ) -> list[dict[str, object]]:
        """Return up to top_k documents scoring at least min_score."""
        q_vec = self._vectorize(tokenize(query))
        if not q_vec:
            return []

        scored: list[dict[str, object]] = []
        for doc, d_vec in zip(self.docs, self.doc_vectors):
            score = sum(q_val * d_vec.get(term, 0.0) for term, q_val in q_vec.items())
            if score >= min_score:
                scored.append(
                    {
                        "doc_id": doc.doc_id,
                        "title": doc.title,
                        "content": doc.content,
                        "source": doc.source,
                        "score": round(score, 4),
                    }
                )

        scored.sort(key=lambda item: float(item["score"]), reverse=True)
        return scored[:top_k]


class RAGState(TypedDict):
    """Shared state passed across the RAG StateGraph."""

    question: str
    documents: list[dict[str, object]]
    context: str
    answer: str
    citations: list[str]
    grounded: bool
    route_taken: str


def build_rag_graph(retriever: SimpleTFIDFRetriever):
    """Compile a minimal RAG StateGraph with safe abstention."""

    def retrieve_node(state: RAGState) -> dict[str, object]:
        hits = retriever.search(state["question"], top_k=2, min_score=0.12)
        return {"documents": hits}

    def augment_node(state: RAGState) -> dict[str, object]:
        blocks = [
            f"[{doc['doc_id']}] {doc['title']}: {doc['content']}"
            for doc in state["documents"]
        ]
        return {"context": "\n".join(blocks)}

    def route_evidence(state: RAGState) -> Literal["generate", "abstain"]:
        return "generate" if state["documents"] else "abstain"

    def generate_node(state: RAGState) -> dict[str, object]:
        # Deterministic offline synthesizer simulating a grounded LLM response.
        sentences = [
            f"{doc['content']} [{doc['doc_id']}]" for doc in state["documents"]
        ]
        citations = [str(doc["doc_id"]) for doc in state["documents"]]
        return {
            "answer": "Based on the indexed docs: " + " ".join(sentences),
            "citations": citations,
            "grounded": True,
            "route_taken": "generate",
        }

    def abstain_node(state: RAGState) -> dict[str, object]:
        del state
        return {
            "answer": (
                "I do not have enough relevant evidence in the knowledge base "
                "to answer this question reliably."
            ),
            "citations": [],
            "grounded": False,
            "route_taken": "abstain",
        }

    workflow = StateGraph(RAGState)
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("augment", augment_node)
    workflow.add_node("generate", generate_node)
    workflow.add_node("abstain", abstain_node)

    workflow.add_edge(START, "retrieve")
    workflow.add_edge("retrieve", "augment")
    workflow.add_conditional_edges(
        "augment",
        route_evidence,
        {"generate": "generate", "abstain": "abstain"},
    )
    workflow.add_edge("generate", END)
    workflow.add_edge("abstain", END)

    return workflow.compile()


def main() -> None:
    """Run sample in-scope and out-of-scope queries and assert invariants."""
    retriever = SimpleTFIDFRetriever(SAMPLE_CORPUS)
    app = build_rag_graph(retriever)

    test_queries = [
        "How does LangGraph manage workflow state and conditional edges?",
        "What is the boiling point of liquid helium?",
    ]

    results: list[RAGState] = []
    for idx, question in enumerate(test_queries, start=1):
        result: RAGState = app.invoke(
            {
                "question": question,
                "documents": [],
                "context": "",
                "answer": "",
                "citations": [],
                "grounded": False,
                "route_taken": "",
            }
        )
        results.append(result)
        doc_summary = [(d["doc_id"], d["score"]) for d in result["documents"]]
        print(f"=== Query {idx}: {question} ===")
        print(f"Retrieved: {doc_summary}")
        print(f"Route:     {result['route_taken']}")
        print(f"Grounded:  {result['grounded']}")
        print(f"Citations: {result['citations']}")
        print(f"Answer:    {result['answer']}\n")

    # Assertions verifying expected grounding and abstention behavior.
    assert results[0]["route_taken"] == "generate"
    assert results[0]["grounded"] is True
    assert "lg-state" in results[0]["citations"]
    assert "[lg-state]" in results[0]["answer"]

    assert results[1]["route_taken"] == "abstain"
    assert results[1]["grounded"] is False
    assert results[1]["citations"] == []
    print("All assertions passed!")


if __name__ == "__main__":
    main()

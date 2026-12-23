"""Offline Agentic RAG Loop with LangGraph (>=1.0.0).

Implements a cyclical retrieve-grade-rewrite workflow with retrieve-or-respond
gating and bounded retries:
    START -> agent_decide -> (direct_answer | retrieve)
    retrieve -> grade_docs -> (generate | rewrite_query -> retrieve | abstain)

Zero API keys, zero network access, and zero external DB installs required.
"""

from __future__ import annotations

import operator
import re
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph


TOKEN_RE = re.compile(r"[a-z0-9]+")

KNOWLEDGE_BASE: list[dict[str, str]] = [
    {
        "doc_id": "lg-state",
        "text": (
            "LangGraph manages workflow memory with a TypedDict state schema and "
            "channel reducers such as operator.add or add_messages."
        ),
    },
    {
        "doc_id": "lg-checkpoint",
        "text": (
            "LangGraph checkpointers like InMemorySaver persist graph snapshots by "
            "thread_id to support multi-turn memory and pause/resume workflows."
        ),
    },
    {
        "doc_id": "rag-retries",
        "text": (
            "Bounded query rewriting uses a max_rewrites counter and recursion_limit "
            "so agentic RAG loops terminate cleanly on unanswerable queries."
        ),
    },
]

REWRITE_HINTS: dict[str, str] = {
    "memory stuff": "langgraph checkpointers thread_id snapshots",
    "box data": "langgraph typeddict state schema reducers",
    "loop forever": "bounded query rewriting max_rewrites recursion_limit",
}

GREETING_WORDS = {"hi", "hello", "hey", "thanks", "thank"}


def tokenize(text: str) -> set[str]:
    return set(TOKEN_RE.findall(text.lower()))


def search_kb(query: str, top_k: int = 2) -> list[dict[str, object]]:
    """Deterministic keyword-overlap retrieval tool."""
    q_tokens = tokenize(query) - {"the", "a", "an", "is", "how", "do", "i", "what", "does", "work", "my", "to"}
    scored: list[dict[str, object]] = []
    for doc in KNOWLEDGE_BASE:
        d_tokens = tokenize(doc["text"])
        overlap = q_tokens & d_tokens
        if overlap:
            score = len(overlap) / max(1, len(q_tokens))
            scored.append({**doc, "score": round(score, 3)})
    scored.sort(key=lambda item: float(item["score"]), reverse=True)
    return scored[:top_k]


class AgenticRAGState(TypedDict):
    """State carried across retrieve-grade-rewrite iterations."""

    question: str
    active_query: str
    documents: list[dict[str, object]]
    docs_relevant: bool
    rewrite_count: int
    max_rewrites: int
    answer: str
    citations: list[str]
    trace: Annotated[list[str], operator.add]


def build_agentic_rag_graph():
    """Compile the cyclical Agentic RAG StateGraph."""

    def agent_decide_node(state: AgenticRAGState) -> dict[str, object]:
        return {"active_query": state["question"], "trace": ["agent_decide"]}

    def route_initial(state: AgenticRAGState) -> Literal["direct_answer", "retrieve"]:
        tokens = tokenize(state["question"])
        if tokens and tokens.issubset(GREETING_WORDS | {"you", "can", "do", "help"}):
            return "direct_answer"
        return "retrieve"

    def direct_answer_node(state: AgenticRAGState) -> dict[str, object]:
        del state
        return {
            "answer": "Hello! Ask me a question about LangGraph state, checkpointers, or RAG retries.",
            "citations": [],
            "trace": ["direct_answer"],
        }

    def retrieve_node(state: AgenticRAGState) -> dict[str, object]:
        hits = search_kb(state["active_query"], top_k=2)
        return {"documents": hits, "trace": ["retrieve"]}

    def grade_docs_node(state: AgenticRAGState) -> dict[str, object]:
        relevant = [d for d in state["documents"] if float(d["score"]) >= 0.4]
        return {
            "documents": relevant,
            "docs_relevant": len(relevant) > 0,
            "trace": ["grade_docs"],
        }

    def route_after_grade(
        state: AgenticRAGState,
    ) -> Literal["generate", "rewrite_query", "abstain"]:
        if state["docs_relevant"]:
            return "generate"
        if state["rewrite_count"] < state["max_rewrites"]:
            return "rewrite_query"
        return "abstain"

    def rewrite_query_node(state: AgenticRAGState) -> dict[str, object]:
        lower_q = state["active_query"].lower()
        rewritten = state["active_query"]
        for phrase, expansion in REWRITE_HINTS.items():
            if phrase in lower_q:
                rewritten = expansion
                break
        else:
            # Generic fallback refinement on subsequent attempts.
            rewritten = f"{state['active_query']} langgraph".strip()
        return {
            "active_query": rewritten,
            "rewrite_count": state["rewrite_count"] + 1,
            "trace": ["rewrite_query"],
        }

    def generate_node(state: AgenticRAGState) -> dict[str, object]:
        citations = [str(d["doc_id"]) for d in state["documents"]]
        body = " ".join(f"{d['text']} [{d['doc_id']}]" for d in state["documents"])
        return {
            "answer": body,
            "citations": citations,
            "trace": ["generate"],
        }

    def abstain_node(state: AgenticRAGState) -> dict[str, object]:
        del state
        return {
            "answer": "I could not find relevant documentation even after rewriting the query.",
            "citations": [],
            "trace": ["abstain"],
        }

    graph = StateGraph(AgenticRAGState)
    graph.add_node("agent_decide", agent_decide_node)
    graph.add_node("direct_answer", direct_answer_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("grade_docs", grade_docs_node)
    graph.add_node("rewrite_query", rewrite_query_node)
    graph.add_node("generate", generate_node)
    graph.add_node("abstain", abstain_node)

    graph.add_edge(START, "agent_decide")
    graph.add_conditional_edges(
        "agent_decide",
        route_initial,
        {"direct_answer": "direct_answer", "retrieve": "retrieve"},
    )
    graph.add_edge("direct_answer", END)
    graph.add_edge("retrieve", "grade_docs")
    graph.add_conditional_edges(
        "grade_docs",
        route_after_grade,
        {
            "generate": "generate",
            "rewrite_query": "rewrite_query",
            "abstain": "abstain",
        },
    )
    graph.add_edge("rewrite_query", "retrieve")
    graph.add_edge("generate", END)
    graph.add_edge("abstain", END)

    return graph.compile()


def _initial_state(question: str, max_rewrites: int = 2) -> AgenticRAGState:
    return {
        "question": question,
        "active_query": "",
        "documents": [],
        "docs_relevant": False,
        "rewrite_count": 0,
        "max_rewrites": max_rewrites,
        "answer": "",
        "citations": [],
        "trace": [],
    }


def main() -> None:
    """Verify direct, first-try hit, rewrite recovery, and bounded abstention paths."""
    app = build_agentic_rag_graph()
    cases = [
        ("direct", "Hello!"),
        ("hit", "How do LangGraph checkpointers use thread_id?"),
        ("rewrite", "How does memory stuff work?"),
        ("abstain", "Explain quantum chromodynamics lattice calculations"),
    ]

    outputs: dict[str, AgenticRAGState] = {}
    for label, question in cases:
        out: AgenticRAGState = app.invoke(
            _initial_state(question),
            config={"recursion_limit": 20},
        )
        outputs[label] = out
        print(f"[{label:<7}] trace={out['trace']}")
        print(f"          citations={out['citations']} | answer={out['answer']}\n")

    assert outputs["direct"]["trace"] == ["agent_decide", "direct_answer"]
    assert outputs["hit"]["trace"] == ["agent_decide", "retrieve", "grade_docs", "generate"]
    assert "lg-checkpoint" in outputs["hit"]["citations"]
    assert "rewrite_query" in outputs["rewrite"]["trace"]
    assert outputs["rewrite"]["trace"][-1] == "generate"
    assert "lg-checkpoint" in outputs["rewrite"]["citations"]
    assert outputs["abstain"]["trace"][-1] == "abstain"
    assert outputs["abstain"]["rewrite_count"] == 2
    print("All assertions passed!")


if __name__ == "__main__":
    main()

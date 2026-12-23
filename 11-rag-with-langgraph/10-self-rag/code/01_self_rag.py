"""Offline Self-RAG Reflection Pipeline with LangGraph (>=1.0.0).

Adapts Self-RAG reflection signals (arXiv:2310.11511) into explicit LangGraph
gates: Retrieve -> ISREL -> Generate -> ISSUP (groundedness) -> ISUSE (usefulness),
with bounded regeneration retries and safe abstention:
    START -> decide_retrieve -> (direct_answer | retrieve)
    retrieve -> grade_relevance -> (generate | abstain)
    generate -> check_supported -> (check_useful | generate [retry] | abstain)
    check_useful -> (finalize | abstain)

Zero API keys, zero network access, and zero external dependencies beyond langgraph.
"""

from __future__ import annotations

import operator
import re
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph


TOKEN_RE = re.compile(r"[a-z0-9]+")
NUM_RE = re.compile(r"\b\d+\b")
STOPWORDS = {
    "the", "a", "an", "is", "are", "how", "what", "when", "does", "do",
    "in", "of", "to", "for", "on", "and", "or", "must", "should", "with",
}

DOCS: list[dict[str, str]] = [
    {
        "doc_id": "policy-keys",
        "text": "Internal API keys must rotate every 90 days and require least-privilege scopes.",
    },
    {
        "doc_id": "policy-audit",
        "text": "Security teams audit failed login alerts within 24 hours of detection.",
    },
    {
        "doc_id": "policy-office",
        "text": "The lunch room closes at 5 PM on Fridays.",
    },
]


def content_tokens(text: str) -> set[str]:
    return set(TOKEN_RE.findall(text.lower())) - STOPWORDS


class SelfRAGState(TypedDict):
    """Typed state tracking retrieval, reflection verdicts, retries, and traces."""

    question: str
    hallucination_mode: Literal["none", "once", "always"]
    docs: list[dict[str, str]]
    draft_answer: str
    is_supported: bool
    is_useful: bool
    unsupported_reasons: list[str]
    gen_attempts: int
    max_gen_retries: int
    status: str
    answer: str
    trace: Annotated[list[str], operator.add]


def build_self_rag_graph():
    """Compile the offline Self-RAG reflection StateGraph."""

    def decide_retrieve_node(state: SelfRAGState) -> dict[str, object]:
        del state
        return {"trace": ["decide_retrieve"]}

    def route_need_retrieval(state: SelfRAGState) -> Literal["direct_answer", "retrieve"]:
        tokens = content_tokens(state["question"])
        if tokens and tokens.issubset({"hello", "hi", "hey", "thanks"}):
            return "direct_answer"
        return "retrieve"

    def direct_answer_node(state: SelfRAGState) -> dict[str, object]:
        del state
        return {
            "status": "direct",
            "answer": "Hello! Ask me about API key rotation or security audit SLAs.",
            "trace": ["direct_answer"],
        }

    def retrieve_node(state: SelfRAGState) -> dict[str, object]:
        q_tokens = content_tokens(state["question"])
        scored: list[tuple[int, dict[str, str]]] = []
        for doc in DOCS:
            overlap = len(q_tokens & content_tokens(doc["text"]))
            if overlap > 0:
                scored.append((overlap, doc))
        scored.sort(key=lambda item: item[0], reverse=True)
        return {"docs": [d for _, d in scored[:2]], "trace": ["retrieve"]}

    def grade_relevance_node(state: SelfRAGState) -> dict[str, object]:
        # ISREL gate: retain only passages with meaningful overlap.
        q_tokens = content_tokens(state["question"])
        relevant = [
            doc
            for doc in state["docs"]
            if len(q_tokens & content_tokens(doc["text"])) / max(1, len(q_tokens)) >= 0.4
        ]
        return {"docs": relevant, "trace": ["grade_relevance"]}

    def route_after_isrel(state: SelfRAGState) -> Literal["generate", "abstain"]:
        return "generate" if state["docs"] else "abstain"

    def generate_node(state: SelfRAGState) -> dict[str, object]:
        attempt = state["gen_attempts"] + 1
        mode = state["hallucination_mode"]
        inject_bad = (mode == "always") or (mode == "once" and attempt == 1)

        if inject_bad:
            draft = "API keys must rotate every 365 days using a quantum blockchain vault."
        else:
            draft = " ".join(f"{doc['text']} [{doc['doc_id']}]" for doc in state["docs"])

        return {
            "draft_answer": draft,
            "gen_attempts": attempt,
            "trace": ["generate"],
        }

    def check_supported_node(state: SelfRAGState) -> dict[str, object]:
        # ISSUP gate: check numeric literals and content-word support against docs.
        context = " ".join(doc["text"] for doc in state["docs"])
        ctx_nums = set(NUM_RE.findall(context))
        ans_clean = re.sub(r"\[[^\]]+\]", "", state["draft_answer"])
        ans_nums = set(NUM_RE.findall(ans_clean))
        bad_nums = sorted(ans_nums - ctx_nums)

        ctx_tokens = content_tokens(context)
        ans_tokens = content_tokens(ans_clean)
        unsupported_words = sorted(ans_tokens - ctx_tokens)
        overlap_ratio = len(ans_tokens & ctx_tokens) / max(1, len(ans_tokens))

        reasons: list[str] = []
        if bad_nums:
            reasons.append(f"unverified_numbers:{bad_nums}")
        if overlap_ratio < 0.85:
            reasons.append(f"unsupported_terms:{unsupported_words[:4]}")

        supported = len(reasons) == 0
        return {
            "is_supported": supported,
            "unsupported_reasons": reasons,
            "trace": ["check_supported"],
        }

    def route_after_issup(state: SelfRAGState) -> Literal["check_useful", "retry_generate", "abstain"]:
        if state["is_supported"]:
            return "check_useful"
        if state["gen_attempts"] <= state["max_gen_retries"]:
            return "retry_generate"
        return "abstain"

    def check_useful_node(state: SelfRAGState) -> dict[str, object]:
        # ISUSE gate: verify the grounded draft addresses the user's question.
        q_tokens = content_tokens(state["question"])
        a_tokens = content_tokens(state["draft_answer"])
        coverage = len(q_tokens & a_tokens) / max(1, len(q_tokens))
        return {"is_useful": coverage >= 0.5, "trace": ["check_useful"]}

    def route_after_isuse(state: SelfRAGState) -> Literal["finalize", "abstain"]:
        return "finalize" if state["is_useful"] else "abstain"

    def finalize_node(state: SelfRAGState) -> dict[str, object]:
        return {
            "status": "accepted",
            "answer": state["draft_answer"],
            "trace": ["finalize"],
        }

    def abstain_node(state: SelfRAGState) -> dict[str, object]:
        del state
        return {
            "status": "abstained",
            "answer": "I cannot provide a verified, grounded answer from the available documents.",
            "trace": ["abstain"],
        }

    graph = StateGraph(SelfRAGState)
    graph.add_node("decide_retrieve", decide_retrieve_node)
    graph.add_node("direct_answer", direct_answer_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("grade_relevance", grade_relevance_node)
    graph.add_node("generate", generate_node)
    graph.add_node("check_supported", check_supported_node)
    graph.add_node("check_useful", check_useful_node)
    graph.add_node("finalize", finalize_node)
    graph.add_node("abstain", abstain_node)

    graph.add_edge(START, "decide_retrieve")
    graph.add_conditional_edges(
        "decide_retrieve",
        route_need_retrieval,
        {"direct_answer": "direct_answer", "retrieve": "retrieve"},
    )
    graph.add_edge("direct_answer", END)
    graph.add_edge("retrieve", "grade_relevance")
    graph.add_conditional_edges(
        "grade_relevance",
        route_after_isrel,
        {"generate": "generate", "abstain": "abstain"},
    )
    graph.add_edge("generate", "check_supported")
    graph.add_conditional_edges(
        "check_supported",
        route_after_issup,
        {
            "check_useful": "check_useful",
            "retry_generate": "generate",
            "abstain": "abstain",
        },
    )
    graph.add_conditional_edges(
        "check_useful",
        route_after_isuse,
        {"finalize": "finalize", "abstain": "abstain"},
    )
    graph.add_edge("finalize", END)
    graph.add_edge("abstain", END)

    return graph.compile()


def _init_state(question: str, mode: Literal["none", "once", "always"]) -> SelfRAGState:
    return {
        "question": question,
        "hallucination_mode": mode,
        "docs": [],
        "draft_answer": "",
        "is_supported": False,
        "is_useful": False,
        "unsupported_reasons": [],
        "gen_attempts": 0,
        "max_gen_retries": 1,
        "status": "",
        "answer": "",
        "trace": [],
    }


def main() -> None:
    """Validate clean acceptance, hallucination repair, and bounded abstention."""
    app = build_self_rag_graph()
    question = "How often must internal API keys rotate?"

    clean: SelfRAGState = app.invoke(_init_state(question, "none"), config={"recursion_limit": 20})
    repaired: SelfRAGState = app.invoke(_init_state(question, "once"), config={"recursion_limit": 20})
    abstained: SelfRAGState = app.invoke(_init_state(question, "always"), config={"recursion_limit": 20})

    for label, res in (("clean", clean), ("repaired", repaired), ("abstained", abstained)):
        print(f"[{label:<9}] status={res['status']:<9} | attempts={res['gen_attempts']} | trace={res['trace']}")
        print(f"            answer: {res['answer']}\n")

    assert clean["status"] == "accepted" and clean["gen_attempts"] == 1
    assert repaired["status"] == "accepted" and repaired["gen_attempts"] == 2
    assert "90 days" in repaired["answer"] and "365" not in repaired["answer"]
    assert abstained["status"] == "abstained" and abstained["gen_attempts"] == 2
    assert "365" not in abstained["answer"]
    print("All assertions passed!")


if __name__ == "__main__":
    main()

"""Offline-runnable Agentic RAG Chatbot (CRAG + Self-RAG) using LangGraph >= 1.0.0.

Demonstrates:
- Query triage bypassing retrieval for simple greetings.
- Hybrid lexical + concept retrieval over a mock internal KB.
- CRAG document relevance grading with bounded query rewrite loop.
- Web search fallback with explicit ``[WEB-#]`` attribution.
- Self-RAG groundedness verification and bounded regeneration loop.

No API keys or network access required.
Run:
    pip install "langgraph>=1.0.0"
    python 15-real-world-projects/04-agentic-rag-chatbot/code/01_agentic_rag_chatbot.py
"""

from __future__ import annotations

import operator
import re
from typing import Annotated, Any, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class DocChunk(TypedDict):
    id: str
    title: str
    text: str
    source_type: Literal["internal", "web"]
    score: float


class RagState(TypedDict):
    original_query: str
    active_query: str
    route: Literal["direct_chat", "retrieve"]
    raw_docs: list[DocChunk]
    relevant_docs: list[DocChunk]
    used_web_fallback: bool
    rewrite_count: int
    max_rewrites: int
    draft_answer: str
    grounded: bool
    useful: bool
    reflection_note: str
    generation_attempts: int
    max_gen_attempts: int
    simulate_hallucination_once: bool
    final_answer: str
    cited_ids: list[str]
    trace: Annotated[list[str], operator.add]


INTERNAL_KB: list[dict[str, str]] = [
    {
        "id": "DOC-1",
        "title": "StateGraph Checkpointing",
        "text": "Use InMemorySaver for local testing and PostgresSaver for durable production thread checkpointing.",
    },
    {
        "id": "DOC-2",
        "title": "Human-in-the-Loop Interrupts",
        "text": "Call interrupt inside a node to pause execution for human approval and resume with Command resume.",
    },
    {
        "id": "DOC-3",
        "title": "Parallel Fan-Out with Send",
        "text": "Return Send objects from conditional edges with operator add reducers to merge parallel worker results.",
    },
]

WEB_INDEX: list[dict[str, str]] = [
    {
        "id": "WEB-1",
        "title": "LangGraph Telemetry Release Notes",
        "text": "OpenTelemetry exporters forward LangGraph superstep latency and token usage spans to monitoring backends.",
    },
]

SYNONYM_MAP: dict[str, str] = {
    "pause": "interrupt",
    "ok": "approval",
    "resume": "command",
    "save": "checkpointing",
    "parallel": "send",
}

CITATION_RE = re.compile(r"\[((?:DOC|WEB)-\d+)\]")
GREETINGS = {"hi", "hello", "hey", "thanks", "thank you", "good morning"}


def tokenize(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 1}


def score_overlap(query: str, text: str) -> float:
    q_tokens = tokenize(query)
    d_tokens = tokenize(text)
    if not q_tokens:
        return 0.0
    return round(len(q_tokens.intersection(d_tokens)) / len(q_tokens), 2)


def triage_query(state: RagState) -> Command[Literal["direct_reply", "retrieve_docs"]]:
    cleaned = re.sub(r"[^\w\s]", "", state["original_query"].strip().lower())
    if cleaned in GREETINGS:
        return Command(
            goto="direct_reply",
            update={"route": "direct_chat", "trace": ["triage_query -> direct_reply"]},
        )
    return Command(
        goto="retrieve_docs",
        update={
            "route": "retrieve",
            "active_query": state["original_query"],
            "trace": ["triage_query -> retrieve_docs"],
        },
    )


def direct_reply(state: RagState) -> dict[str, Any]:
    return {
        "final_answer": "Hello! Ask me anything about LangGraph state, interrupts, persistence, or orchestration.",
        "grounded": True,
        "useful": True,
        "cited_ids": [],
        "trace": ["direct_reply: skipped retrieval"],
    }


def retrieve_docs(state: RagState) -> dict[str, Any]:
    hits: list[DocChunk] = []
    for doc in INTERNAL_KB:
        s = score_overlap(state["active_query"], f"{doc['title']} {doc['text']}")
        if s > 0:
            hits.append(
                {
                    "id": doc["id"],
                    "title": doc["title"],
                    "text": doc["text"],
                    "source_type": "internal",
                    "score": s,
                }
            )
    hits.sort(key=lambda d: d["score"], reverse=True)
    return {
        "raw_docs": hits,
        "trace": [f"retrieve_docs: '{state['active_query']}' -> {len(hits)} hit(s)"],
    }


def grade_documents(
    state: RagState,
) -> Command[Literal["generate_answer", "rewrite_query", "web_fallback"]]:
    relevant = [doc for doc in state["raw_docs"] if doc["score"] >= 0.40]
    if relevant:
        return Command(
            goto="generate_answer",
            update={
                "relevant_docs": relevant,
                "trace": [f"grade_documents: {len(relevant)} relevant -> generate_answer"],
            },
        )
    if state["rewrite_count"] < state["max_rewrites"]:
        return Command(
            goto="rewrite_query",
            update={
                "relevant_docs": [],
                "trace": ["grade_documents: weak recall -> rewrite_query"],
            },
        )
    return Command(
        goto="web_fallback",
        update={
            "relevant_docs": [],
            "trace": ["grade_documents: rewrite budget spent -> web_fallback"],
        },
    )


def rewrite_query(state: RagState) -> dict[str, Any]:
    words = re.findall(r"[a-z0-9]+", state["active_query"].lower())
    expanded = [SYNONYM_MAP.get(w, w) for w in words]
    new_query = " ".join(expanded)
    return {
        "active_query": new_query,
        "rewrite_count": state["rewrite_count"] + 1,
        "trace": [f"rewrite_query: '{state['active_query']}' -> '{new_query}'"],
    }


def web_fallback(state: RagState) -> dict[str, Any]:
    hits: list[DocChunk] = []
    for doc in WEB_INDEX:
        s = score_overlap(state["original_query"], f"{doc['title']} {doc['text']}")
        if s >= 0.20:
            hits.append(
                {
                    "id": doc["id"],
                    "title": doc["title"],
                    "text": doc["text"],
                    "source_type": "web",
                    "score": s,
                }
            )
    return {
        "relevant_docs": hits,
        "used_web_fallback": True,
        "trace": [f"web_fallback: retrieved {len(hits)} external item(s)"],
    }


def generate_answer(state: RagState) -> dict[str, Any]:
    attempt = state["generation_attempts"] + 1
    docs = state["relevant_docs"]
    if not docs:
        return {
            "draft_answer": "I do not have enough verified documentation to answer that question.",
            "generation_attempts": attempt,
            "trace": [f"generate_answer (attempt={attempt}): abstained (no docs)"],
        }

    # Simulate an unsupported sentence on attempt 1 when requested to test Self-RAG catch.
    if state["simulate_hallucination_once"] and attempt == 1:
        draft = "LangGraph automatically deploys to Mars with zero configuration."
    else:
        draft = " ".join(f"{doc['text']} [{doc['id']}]" for doc in docs[:2])

    return {
        "draft_answer": draft,
        "generation_attempts": attempt,
        "trace": [f"generate_answer (attempt={attempt}): drafted from {[d['id'] for d in docs[:2]]}"],
    }


def verify_answer(
    state: RagState,
) -> Command[Literal["generate_answer", "finalize"]]:
    draft = state["draft_answer"]
    valid_ids = {d["id"] for d in state["relevant_docs"]}

    if not state["relevant_docs"]:
        grounded = True
        useful = True
        cited: list[str] = []
        note = "Grounded abstention."
    else:
        found = CITATION_RE.findall(draft)
        invalid = [cid for cid in found if cid not in valid_ids]
        cited = sorted({cid for cid in found if cid in valid_ids})
        grounded = bool(cited) and not invalid
        # Check usefulness against original_query (not rewritten active_query!).
        useful = score_overlap(state["original_query"], draft) > 0 or bool(cited)
        note = "Grounded and relevant." if (grounded and useful) else "Missing valid citation support."

    passed = grounded and useful
    if passed or state["generation_attempts"] >= state["max_gen_attempts"]:
        return Command(
            goto="finalize",
            update={
                "grounded": grounded,
                "useful": useful,
                "cited_ids": cited,
                "reflection_note": note,
                "trace": [f"verify_answer: grounded={grounded} useful={useful} -> finalize"],
            },
        )

    return Command(
        goto="generate_answer",
        update={
            "grounded": grounded,
            "useful": useful,
            "cited_ids": cited,
            "reflection_note": note,
            "trace": [f"verify_answer: failed ({note}) -> generate_answer"],
        },
    )


def finalize(state: RagState) -> dict[str, Any]:
    prefix = "" if state["grounded"] else "[Low Confidence Warning] "
    sources = ""
    if state["cited_ids"]:
        label = " (includes external web fallback)" if state["used_web_fallback"] else ""
        sources = f"\nSources{label}: {', '.join(f'[{cid}]' for cid in state['cited_ids'])}"
    return {
        "final_answer": f"{prefix}{state['draft_answer']}{sources}",
        "trace": ["finalize: emitted final answer"],
    }


def build_rag_graph() -> Any:
    builder = StateGraph(RagState)
    builder.add_node("triage_query", triage_query)
    builder.add_node("direct_reply", direct_reply)
    builder.add_node("retrieve_docs", retrieve_docs)
    builder.add_node("grade_documents", grade_documents)
    builder.add_node("rewrite_query", rewrite_query)
    builder.add_node("web_fallback", web_fallback)
    builder.add_node("generate_answer", generate_answer)
    builder.add_node("verify_answer", verify_answer)
    builder.add_node("finalize", finalize)

    builder.add_edge(START, "triage_query")
    builder.add_edge("direct_reply", END)
    builder.add_edge("retrieve_docs", "grade_documents")
    builder.add_edge("rewrite_query", "retrieve_docs")
    builder.add_edge("web_fallback", "generate_answer")
    builder.add_edge("generate_answer", "verify_answer")
    builder.add_edge("finalize", END)

    return builder.compile(checkpointer=InMemorySaver())


def make_turn_state(query: str, *, simulate_hallucination_once: bool = False) -> RagState:
    """Explicitly reset per-turn RAG fields so prior turns never leak citations."""
    return {
        "original_query": query,
        "active_query": "",
        "route": "retrieve",
        "raw_docs": [],
        "relevant_docs": [],
        "used_web_fallback": False,
        "rewrite_count": 0,
        "max_rewrites": 1,
        "draft_answer": "",
        "grounded": False,
        "useful": False,
        "reflection_note": "",
        "generation_attempts": 0,
        "max_gen_attempts": 2,
        "simulate_hallucination_once": simulate_hallucination_once,
        "final_answer": "",
        "cited_ids": [],
        "trace": [],
    }


def main() -> None:
    graph = build_rag_graph()

    # S1: Greeting bypasses retrieval.
    r1 = graph.invoke(make_turn_state("Hello!"), config={"configurable": {"thread_id": "rag-1"}})
    print(f"[S1 Greeting] route={r1['route']} | trace_len={len(r1['trace'])}")
    assert r1["route"] == "direct_chat" and not r1["raw_docs"]

    # S2: Informal phrasing triggers CRAG rewrite and succeeds on internal KB.
    r2 = graph.invoke(make_turn_state("pause human ok"), config={"configurable": {"thread_id": "rag-2"}})
    print(f"[S2 Rewrite] rewrites={r2['rewrite_count']} web={r2['used_web_fallback']} grounded={r2['grounded']} | citations={r2['cited_ids']}")
    assert r2["rewrite_count"] == 1
    assert r2["used_web_fallback"] is False
    assert r2["grounded"] is True and "DOC-2" in r2["cited_ids"]

    # S3: Missing internal topic triggers web fallback with transparent [WEB-1] citation.
    r3 = graph.invoke(
        make_turn_state("How do OpenTelemetry exporters report latency?"),
        config={"configurable": {"thread_id": "rag-3"}},
    )
    print(f"[S3 Web Fallback] rewrites={r3['rewrite_count']} web={r3['used_web_fallback']} grounded={r3['grounded']} | citations={r3['cited_ids']}")
    assert r3["used_web_fallback"] is True
    assert r3["grounded"] is True and "WEB-1" in r3["cited_ids"]

    # S4: Simulated hallucination on attempt 1 caught by Self-RAG verify_answer and repaired on attempt 2.
    r4 = graph.invoke(
        make_turn_state("How does checkpointing work?", simulate_hallucination_once=True),
        config={"configurable": {"thread_id": "rag-4"}},
    )
    print(f"[S4 Hallucination Recovery] attempts={r4['generation_attempts']} grounded={r4['grounded']} | citations={r4['cited_ids']}")
    assert r4["generation_attempts"] == 2
    assert r4["grounded"] is True and "DOC-1" in r4["cited_ids"]

    print("All assertions passed.")


if __name__ == "__main__":
    main()

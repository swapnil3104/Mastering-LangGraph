"""Offline RAG Evaluation & CI Release Gate with LangGraph (>=1.0.0).

Scores a golden RAG dataset across both retrieval and generation layers:
    START -> score_retrieval -> score_generation -> aggregate_metrics
          -> (pass_gate | fail_gate) -> END

Metrics computed deterministically with zero API keys or external eval frameworks:
  - Retrieval:  Recall@K, Precision@K, Hit Rate@K, MRR
  - Generation: Faithfulness (numeric + token support), Answer Relevance
  - Citations:  Citation Validity (all inline [doc_id] exist in retrieved docs)
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


TOKEN_RE = re.compile(r"[a-z0-9]+")
NUM_RE = re.compile(r"\b\d+\b")
CITATION_RE = re.compile(r"\[([^\]]+)\]")
STOPWORDS = {
    "the", "a", "an", "is", "are", "how", "what", "when", "does", "do",
    "in", "of", "to", "for", "on", "and", "or", "must", "with", "based",
}


@dataclass(frozen=True)
class EvalSample:
    """Single golden RAG evaluation record."""

    sample_id: str
    question: str
    relevant_doc_ids: list[str]
    retrieved_doc_ids: list[str]
    retrieved_texts: dict[str, str]
    answer: str


def content_tokens(text: str) -> set[str]:
    return set(TOKEN_RE.findall(text.lower())) - STOPWORDS


def reciprocal_rank(retrieved_ids: list[str], relevant_ids: set[str]) -> float:
    for rank, doc_id in enumerate(retrieved_ids, start=1):
        if doc_id in relevant_ids:
            return 1.0 / rank
    return 0.0


def citation_validity(answer: str, retrieved_ids: set[str]) -> float:
    cited = CITATION_RE.findall(answer)
    if not cited:
        return 0.0
    valid = sum(1 for cid in cited if cid in retrieved_ids)
    return valid / len(cited)


def faithfulness_score(answer: str, context_text: str) -> float:
    """Deterministic groundedness proxy combining token overlap and number fidelity."""
    clean_ans = CITATION_RE.sub("", answer)
    ans_tokens = content_tokens(clean_ans)
    if not ans_tokens:
        return 0.0
    ctx_tokens = content_tokens(context_text)
    tok_support = len(ans_tokens & ctx_tokens) / len(ans_tokens)

    ans_nums = set(NUM_RE.findall(clean_ans))
    ctx_nums = set(NUM_RE.findall(context_text))
    num_penalty = 0.0 if ans_nums.issubset(ctx_nums) else 0.35
    return max(0.0, tok_support - num_penalty)


def answer_relevance_score(question: str, answer: str) -> float:
    q_tokens = content_tokens(question)
    if not q_tokens:
        return 0.0
    a_tokens = content_tokens(CITATION_RE.sub("", answer))
    return len(q_tokens & a_tokens) / len(q_tokens)


class EvalState(TypedDict):
    """Typed state shared across the evaluation & release-gate graph."""

    run_name: str
    samples: list[EvalSample]
    thresholds: dict[str, float]
    retrieval_rows: list[dict[str, float]]
    generation_rows: list[dict[str, float]]
    aggregates: dict[str, float]
    violations: list[str]
    gate_status: str


def build_eval_graph():
    """Compile the deterministic RAG evaluation & CI gating StateGraph."""

    def score_retrieval_node(state: EvalState) -> dict[str, object]:
        rows: list[dict[str, float]] = []
        for s in state["samples"]:
            rel_set = set(s.relevant_doc_ids)
            ret_list = s.retrieved_doc_ids
            hits = len(set(ret_list) & rel_set)
            rows.append(
                {
                    "recall_at_k": hits / max(1, len(rel_set)),
                    "precision_at_k": hits / max(1, len(ret_list)),
                    "hit_rate": 1.0 if hits > 0 else 0.0,
                    "mrr": reciprocal_rank(ret_list, rel_set),
                }
            )
        return {"retrieval_rows": rows}

    def score_generation_node(state: EvalState) -> dict[str, object]:
        rows: list[dict[str, float]] = []
        for s in state["samples"]:
            context = " ".join(s.retrieved_texts.get(did, "") for did in s.retrieved_doc_ids)
            rows.append(
                {
                    "faithfulness": faithfulness_score(s.answer, context),
                    "answer_relevance": answer_relevance_score(s.question, s.answer),
                    "citation_validity": citation_validity(s.answer, set(s.retrieved_doc_ids)),
                }
            )
        return {"generation_rows": rows}

    def aggregate_metrics_node(state: EvalState) -> dict[str, object]:
        n = max(1, len(state["samples"]))
        agg: dict[str, float] = {}
        for key in ("recall_at_k", "precision_at_k", "hit_rate", "mrr"):
            agg[key] = round(sum(r[key] for r in state["retrieval_rows"]) / n, 3)
        for key in ("faithfulness", "answer_relevance", "citation_validity"):
            agg[key] = round(sum(r[key] for r in state["generation_rows"]) / n, 3)

        violations: list[str] = []
        for metric, minimum in state["thresholds"].items():
            actual = agg.get(metric, 0.0)
            if actual < minimum:
                violations.append(f"{metric}: {actual:.3f} < {minimum:.3f}")
        return {"aggregates": agg, "violations": violations}

    def route_gate(state: EvalState) -> Literal["pass_gate", "fail_gate"]:
        return "pass_gate" if not state["violations"] else "fail_gate"

    def pass_gate_node(state: EvalState) -> dict[str, object]:
        del state
        return {"gate_status": "PASSED"}

    def fail_gate_node(state: EvalState) -> dict[str, object]:
        del state
        return {"gate_status": "FAILED"}

    graph = StateGraph(EvalState)
    graph.add_node("score_retrieval", score_retrieval_node)
    graph.add_node("score_generation", score_generation_node)
    graph.add_node("aggregate_metrics", aggregate_metrics_node)
    graph.add_node("pass_gate", pass_gate_node)
    graph.add_node("fail_gate", fail_gate_node)

    graph.add_edge(START, "score_retrieval")
    graph.add_edge("score_retrieval", "score_generation")
    graph.add_edge("score_generation", "aggregate_metrics")
    graph.add_conditional_edges(
        "aggregate_metrics",
        route_gate,
        {"pass_gate": "pass_gate", "fail_gate": "fail_gate"},
    )
    graph.add_edge("pass_gate", END)
    graph.add_edge("fail_gate", END)

    return graph.compile()


HEALTHY_RUN: list[EvalSample] = [
    EvalSample(
        sample_id="q1",
        question="How often must API keys rotate?",
        relevant_doc_ids=["policy-keys"],
        retrieved_doc_ids=["policy-keys", "policy-audit"],
        retrieved_texts={
            "policy-keys": "API keys must rotate every 90 days for security.",
            "policy-audit": "Audit logs are retained for 365 days.",
        },
        answer="API keys must rotate every 90 days for security. [policy-keys]",
    ),
    EvalSample(
        sample_id="q2",
        question="What does ERR-429 indicate?",
        relevant_doc_ids=["err-429"],
        retrieved_doc_ids=["err-429", "retry-guide"],
        retrieved_texts={
            "err-429": "ERR-429 indicates rate limit exceeded; retry with backoff.",
            "retry-guide": "Use exponential backoff with jitter.",
        },
        answer="ERR-429 indicates rate limit exceeded; retry with backoff. [err-429]",
    ),
]

REGRESSED_RUN: list[EvalSample] = [
    HEALTHY_RUN[0],
    EvalSample(
        sample_id="q2",
        question="What does ERR-429 indicate?",
        relevant_doc_ids=["err-429"],
        retrieved_doc_ids=["policy-audit", "retry-guide"],  # missed err-429!
        retrieved_texts={
            "policy-audit": "Audit logs are retained for 365 days.",
            "retry-guide": "Use exponential backoff with jitter.",
        },
        answer="ERR-429 means wait 99 seconds then contact blockchain support. [fake-doc]",
    ),
]

CI_THRESHOLDS: dict[str, float] = {
    "recall_at_k": 0.80,
    "mrr": 0.75,
    "faithfulness": 0.85,
    "answer_relevance": 0.70,
    "citation_validity": 1.00,
}


def main() -> None:
    """Compare a healthy baseline against a regressed candidate through the CI gate."""
    app = build_eval_graph()

    healthy: EvalState = app.invoke(
        {
            "run_name": "healthy_baseline",
            "samples": HEALTHY_RUN,
            "thresholds": CI_THRESHOLDS,
            "retrieval_rows": [],
            "generation_rows": [],
            "aggregates": {},
            "violations": [],
            "gate_status": "",
        }
    )
    regressed: EvalState = app.invoke(
        {
            "run_name": "regressed_candidate",
            "samples": REGRESSED_RUN,
            "thresholds": CI_THRESHOLDS,
            "retrieval_rows": [],
            "generation_rows": [],
            "aggregates": {},
            "violations": [],
            "gate_status": "",
        }
    )

    for res in (healthy, regressed):
        print(f"=== Run: {res['run_name']} ===")
        print(f"Gate:       {res['gate_status']} | violations={res['violations']}")
        print(f"Aggregates: {res['aggregates']}\n")

    assert healthy["gate_status"] == "PASSED"
    assert healthy["aggregates"]["recall_at_k"] == 1.0
    assert healthy["aggregates"]["mrr"] == 1.0
    assert healthy["aggregates"]["citation_validity"] == 1.0

    assert regressed["gate_status"] == "FAILED"
    assert regressed["aggregates"]["recall_at_k"] == 0.5
    assert regressed["aggregates"]["citation_validity"] == 0.5
    assert len(regressed["violations"]) >= 3
    print("All assertions passed!")


if __name__ == "__main__":
    main()

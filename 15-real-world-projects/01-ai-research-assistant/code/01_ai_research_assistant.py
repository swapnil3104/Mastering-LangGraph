"""Offline-runnable AI Research Assistant capstone using LangGraph >= 1.0.0.

Demonstrates:
- Dynamic map-reduce fan-out via ``Send`` across academic, docs, and news channels.
- Concurrent-safe aggregation via ``Annotated[list[...], operator.add]``.
- URL canonicalization, deduplication, and credibility ranking.
- Bounded grounding-verification loop (draft -> verify -> revise -> finalize).
- ``RetryPolicy`` and ``InMemorySaver`` checkpointing.

No API keys or network access required.
Run:
    pip install "langgraph>=1.0.0"
    python 15-real-world-projects/01-ai-research-assistant/code/01_ai_research_assistant.py
"""

from __future__ import annotations

import operator
import re
from typing import Annotated, Any, Literal, TypedDict
from urllib.parse import urlsplit, urlunsplit

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy, Send

SourceChannel = Literal["academic", "docs", "news"]


class SearchTask(TypedDict):
    sub_query: str
    source: SourceChannel


class EvidenceItem(TypedDict):
    id: str
    title: str
    url: str
    source: SourceChannel
    snippet: str
    credibility: float
    relevance: float


class VerificationResult(TypedDict):
    passed: bool
    score: float
    cited_ids: list[str]
    warnings: list[str]


class ResearchState(TypedDict):
    query: str
    sub_queries: list[SearchTask]
    raw_evidence: Annotated[list[EvidenceItem], operator.add]
    curated_evidence: list[EvidenceItem]
    draft_report: str
    verification: VerificationResult
    revision_count: int
    max_revisions: int
    final_report: str
    audit_log: Annotated[list[str], operator.add]


class SearchWorkerState(TypedDict):
    task: SearchTask


# Deterministic offline corpus (includes an intentional duplicate URL across query hits).
MOCK_CORPUS: dict[SourceChannel, list[dict[str, Any]]] = {
    "academic": [
        {
            "title": "Durable Execution for Agentic Workflows",
            "url": "https://arxiv.example.org/durable-agents?utm_source=feed",
            "snippet": "Step-level checkpointing lets stateful agents resume from the last committed superstep after crashes.",
            "credibility": 0.95,
            "keywords": ("durable", "checkpoint", "agent", "stateful", "execution"),
        },
        {
            "title": "Evaluating Citation Grounding in Long-Form Synthesis",
            "url": "https://arxiv.example.org/citation-grounding",
            "snippet": "Structured verification loops lower unsupported claim rates compared to single-shot generation.",
            "credibility": 0.93,
            "keywords": ("grounding", "citation", "verification", "synthesis"),
        },
    ],
    "docs": [
        {
            "title": "LangGraph Graph API & Persistence Guide",
            "url": "https://docs.langchain.example/langgraph-persistence/",
            "snippet": "Explicit typed state schemas and append reducers eliminate race conditions during parallel fan-out search.",
            "credibility": 0.92,
            "keywords": ("durable", "state", "reducer", "parallel", "agent", "langgraph"),
        },
        {
            "title": "Durable Execution for Agentic Workflows",
            "url": "https://arxiv.example.org/durable-agents",
            "snippet": "Mirror copy of the durable execution paper indexed inside documentation notes.",
            "credibility": 0.80,
            "keywords": ("durable", "execution", "agent", "stateful"),
        },
    ],
    "news": [
        {
            "title": "Production Reliability Patterns for AI Research Systems",
            "url": "https://engineering.example.com/ai-reliability",
            "snippet": "Bounded evaluation loops with deterministic grounding checks catch uncited claims before delivery.",
            "credibility": 0.78,
            "keywords": ("production", "reliability", "trade-offs", "agent", "research"),
        },
    ],
}

CITATION_RE = re.compile(r"\[(S\d+)\]")


def canonicalize_url(raw_url: str) -> str:
    """Strip tracking query params, fragments, and trailing slashes for dedupe."""
    parts = urlsplit(raw_url.strip().lower())
    clean_path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme, parts.netloc, clean_path, "", ""))


def decompose_query(state: ResearchState) -> dict[str, Any]:
    """Break the user query into targeted sub-queries across source channels."""
    query = state["query"]
    tasks: list[SearchTask] = [
        {"sub_query": f"{query} formal architecture", "source": "academic"},
        {"sub_query": f"{query} state reducers persistence", "source": "docs"},
        {"sub_query": f"{query} production reliability trade-offs", "source": "news"},
    ]
    return {
        "sub_queries": tasks,
        "audit_log": [f"decompose_query: created {len(tasks)} tasks"],
    }


def dispatch_searches(state: ResearchState) -> list[Send] | str:
    """Emit one parallel Send payload per SearchTask."""
    if not state["sub_queries"]:
        return "rank_and_dedupe"
    return [Send("search_source", {"task": task}) for task in state["sub_queries"]]


def search_source(state: SearchWorkerState) -> dict[str, Any]:
    """Execute one channel-scoped deterministic search."""
    task = state["task"]
    channel = task["source"]
    tokens = set(re.findall(r"[a-z]+", task["sub_query"].lower()))
    hits: list[EvidenceItem] = []

    for doc in MOCK_CORPUS[channel]:
        overlap = len(tokens.intersection(doc["keywords"]))
        relevance = round(min(1.0, overlap / max(1, len(doc["keywords"]))), 2)
        if overlap > 0:
            hits.append(
                {
                    "id": "",
                    "title": doc["title"],
                    "url": doc["url"],
                    "source": channel,
                    "snippet": doc["snippet"],
                    "credibility": doc["credibility"],
                    "relevance": relevance,
                }
            )

    return {
        "raw_evidence": hits,
        "audit_log": [f"search_source[{channel}]: retrieved {len(hits)} items"],
    }


def rank_and_dedupe(state: ResearchState) -> dict[str, Any]:
    """Deduplicate by canonical URL (keeping highest credibility) and assign S# IDs."""
    by_url: dict[str, EvidenceItem] = {}
    for item in state["raw_evidence"]:
        key = canonicalize_url(item["url"])
        existing = by_url.get(key)
        if existing is None or item["credibility"] > existing["credibility"]:
            by_url[key] = dict(item, url=key)  # type: ignore[assignment]

    ranked = sorted(
        by_url.values(),
        key=lambda x: (x["credibility"], x["relevance"]),
        reverse=True,
    )

    curated: list[EvidenceItem] = []
    for idx, item in enumerate(ranked, start=1):
        curated.append({**item, "id": f"S{idx}"})

    removed = len(state["raw_evidence"]) - len(curated)
    return {
        "curated_evidence": curated,
        "audit_log": [f"rank_and_dedupe: kept {len(curated)}, removed {removed} duplicate(s)"],
    }


def synthesize_report(state: ResearchState) -> dict[str, Any]:
    """Generate a Markdown brief; intentionally omit one citation on draft 0 to test repair."""
    evidence = state["curated_evidence"]
    rev = state["revision_count"]
    bullets: list[str] = []

    for idx, item in enumerate(evidence[:3]):
        # Simulate an uncited claim on the very first pass so verify_grounding triggers a revision.
        if rev == 0 and idx == len(evidence[:3]) - 1:
            bullets.append(f"- {item['snippet']}")
        else:
            bullets.append(f"- {item['snippet']} [{item['id']}]")

    draft = (
        f"# Research Brief: {state['query']}\n\n"
        "## Key Findings\n"
        + "\n".join(bullets)
    )
    return {
        "draft_report": draft,
        "audit_log": [f"synthesize_report: generated draft rev={rev}"],
    }


def verify_grounding(state: ResearchState) -> dict[str, Any]:
    """Check that every finding bullet cites at least one valid curated source ID."""
    valid_ids = {item["id"] for item in state["curated_evidence"]}
    finding_lines = [
        line.strip()
        for line in state["draft_report"].splitlines()
        if line.strip().startswith("- ")
    ]

    warnings: list[str] = []
    cited_ids: list[str] = []
    grounded_count = 0

    for idx, line in enumerate(finding_lines, start=1):
        found = CITATION_RE.findall(line)
        valid_found = [cid for cid in found if cid in valid_ids]
        invalid_found = [cid for cid in found if cid not in valid_ids]
        if invalid_found:
            warnings.append(f"Bullet {idx} references unknown IDs: {invalid_found}")
        if valid_found:
            grounded_count += 1
            cited_ids.extend(valid_found)
        else:
            warnings.append(f"Bullet {idx} is missing a valid citation.")

    distinct_cited = sorted(set(cited_ids))
    score = round(grounded_count / max(1, len(finding_lines)), 2)
    min_required = min(2, len(valid_ids))
    passed = score == 1.0 and len(distinct_cited) >= min_required and not warnings

    next_rev = state["revision_count"] if passed else state["revision_count"] + 1
    result: VerificationResult = {
        "passed": passed,
        "score": score,
        "cited_ids": distinct_cited,
        "warnings": warnings,
    }
    return {
        "verification": result,
        "revision_count": next_rev,
        "audit_log": [f"verify_grounding: passed={passed} score={score:.2f} warnings={len(warnings)}"],
    }


def route_after_verify(state: ResearchState) -> Literal["synthesize_report", "finalize_report"]:
    """Loop back for revision only when failed and within max_revisions."""
    if not state["verification"]["passed"] and state["revision_count"] <= state["max_revisions"]:
        return "synthesize_report"
    return "finalize_report"


def finalize_report(state: ResearchState) -> dict[str, Any]:
    """Attach verification summary and bibliography to produce final_report."""
    ver = state["verification"]
    sources_section = "\n".join(
        f"- [{item['id']}] ({item['source']}, credibility={item['credibility']:.2f}) "
        f"{item['title']} — {item['url']}"
        for item in state["curated_evidence"]
    )
    final = (
        f"{state['draft_report']}\n\n"
        "## Verification Status\n"
        f"- Passed: {ver['passed']} | Score: {ver['score']:.2f} | "
        f"Revisions: {state['revision_count']} | Distinct Citations: {len(ver['cited_ids'])}\n\n"
        "## Sources\n"
        f"{sources_section}"
    )
    return {
        "final_report": final,
        "audit_log": ["finalize_report: assembled final research brief"],
    }


def build_research_graph() -> Any:
    """Compile the AI Research Assistant StateGraph with checkpointing."""
    builder = StateGraph(ResearchState)
    builder.add_node("decompose_query", decompose_query)
    builder.add_node(
        "search_source",
        search_source,
        retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.1),
    )
    builder.add_node("rank_and_dedupe", rank_and_dedupe)
    builder.add_node("synthesize_report", synthesize_report)
    builder.add_node("verify_grounding", verify_grounding)
    builder.add_node("finalize_report", finalize_report)

    builder.add_edge(START, "decompose_query")
    builder.add_conditional_edges(
        "decompose_query",
        dispatch_searches,
        ["search_source", "rank_and_dedupe"],
    )
    builder.add_edge("search_source", "rank_and_dedupe")
    builder.add_edge("rank_and_dedupe", "synthesize_report")
    builder.add_edge("synthesize_report", "verify_grounding")
    builder.add_conditional_edges(
        "verify_grounding",
        route_after_verify,
        {
            "synthesize_report": "synthesize_report",
            "finalize_report": "finalize_report",
        },
    )
    builder.add_edge("finalize_report", END)

    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    graph = build_research_graph()
    config = {"configurable": {"thread_id": "research-demo-001"}}
    initial_state: ResearchState = {
        "query": "Compare durable execution patterns in stateful AI agents",
        "sub_queries": [],
        "raw_evidence": [],
        "curated_evidence": [],
        "draft_report": "",
        "verification": {"passed": False, "score": 0.0, "cited_ids": [], "warnings": []},
        "revision_count": 0,
        "max_revisions": 2,
        "final_report": "",
        "audit_log": [],
    }

    result = graph.invoke(initial_state, config=config)

    print("=== AI Research Assistant Report ===")
    print(result["final_report"])
    print("\n=== Audit Log ===")
    for entry in result["audit_log"]:
        print(" ", entry)

    # End-to-end assertions verifying deduplication, revision recovery, and checkpointing.
    assert len(result["sub_queries"]) == 3, "Expected 3 decomposed tasks"
    assert len(result["curated_evidence"]) < len(result["raw_evidence"]), "Expected duplicate URL collapse"
    assert result["revision_count"] == 1, f"Expected 1 revision cycle, got {result['revision_count']}"
    assert result["verification"]["passed"] is True, "Expected final verification to pass"
    assert result["verification"]["score"] == 1.0, "Expected full citation coverage"
    assert len(result["verification"]["cited_ids"]) >= 2, "Expected at least 2 distinct cited sources"

    state_snapshot = graph.get_state(config)
    assert state_snapshot.values["final_report"] == result["final_report"]
    history = list(graph.get_state_history(config))
    assert len(history) >= 6, "Expected multi-step checkpoint history"
    print("\nAll assertions passed.")


if __name__ == "__main__":
    main()

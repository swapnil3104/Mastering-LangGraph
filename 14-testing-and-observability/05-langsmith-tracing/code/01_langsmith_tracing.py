"""Offline LangSmith tracing structure & callback instrumentation example.

Demonstrates ``RunnableConfig`` tags/metadata, custom callback trace capture,
and how ``LANGSMITH_TRACING`` / ``@traceable`` fit around a ``StateGraph`` —
all executing 100% offline with zero network calls or API keys.

Run:
    python 14-testing-and-observability/05-langsmith-tracing/code/01_langsmith_tracing.py
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any
from typing_extensions import TypedDict

from langchain_core.callbacks import BaseCallbackHandler
from langgraph.graph import END, START, StateGraph


class RagState(TypedDict, total=False):
    """State for a minimal traced retrieval-augmented workflow."""

    question: str
    docs: list[str]
    answer: str


@dataclass
class TraceSpan:
    """In-memory span mirroring key fields of a LangSmith run tree node."""

    name: str
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    inputs: dict[str, Any] = field(default_factory=dict)
    outputs: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


class InMemoryTraceCollector(BaseCallbackHandler):
    """Offline callback handler capturing chain start/end/error events."""

    def __init__(self) -> None:
        self.spans: list[TraceSpan] = []
        self._active: dict[str, TraceSpan] = {}

    def on_chain_start(
        self,
        serialized: dict[str, Any],
        inputs: dict[str, Any],
        *,
        run_id: Any,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        name = kwargs.get("name") or (serialized or {}).get("name") or "chain"
        span = TraceSpan(
            name=name,
            tags=list(tags or []),
            metadata=dict(metadata or {}),
            inputs=dict(inputs) if isinstance(inputs, dict) else {"value": inputs},
        )
        self._active[str(run_id)] = span
        self.spans.append(span)

    def on_chain_end(
        self,
        outputs: dict[str, Any],
        *,
        run_id: Any,
        **kwargs: Any,
    ) -> None:
        span = self._active.pop(str(run_id), None)
        if span is not None:
            span.outputs = (
                dict(outputs) if isinstance(outputs, dict) else {"value": outputs}
            )

    def on_chain_error(
        self,
        error: BaseException,
        *,
        run_id: Any,
        **kwargs: Any,
    ) -> None:
        span = self._active.pop(str(run_id), None)
        if span is not None:
            span.error = f"{type(error).__name__}: {error}"


def resolve_tracing_env(env: dict[str, str] | None = None) -> dict[str, str]:
    """Read current LangSmith environment variables without enabling network calls."""
    source = env if env is not None else dict(os.environ)
    return {
        "tracing": source.get("LANGSMITH_TRACING", "false"),
        "project": source.get("LANGSMITH_PROJECT", "default"),
        "has_api_key": "true" if source.get("LANGSMITH_API_KEY") else "false",
    }


def retrieve_docs(state: RagState) -> dict[str, Any]:
    """Deterministic local retriever node."""
    query = state.get("question", "").lower()
    corpus = [
        "LangSmith tracing uses LANGSMITH_TRACING=true and LANGSMITH_API_KEY.",
        "Tags and metadata on RunnableConfig let you filter traces by tenant or env.",
        "InMemorySaver isolates checkpoint state per thread_id in tests.",
    ]
    hits = [doc for doc in corpus if any(tok in doc.lower() for tok in query.split())]
    return {"docs": hits or corpus[:1]}


def draft_answer(state: RagState) -> dict[str, Any]:
    """Synthesize a concise answer from retrieved docs."""
    docs = state.get("docs", [])
    return {"answer": f"Based on {len(docs)} doc(s): {docs[0]}"}


def build_traced_graph():
    """Compile a minimal RAG StateGraph ready for callback and LangSmith tracing."""
    builder = StateGraph(RagState)
    builder.add_node("retrieve", retrieve_docs)
    builder.add_node("draft", draft_answer)
    builder.add_edge(START, "retrieve")
    builder.add_edge("retrieve", "draft")
    builder.add_edge("draft", END)
    return builder.compile()


def test_tracing_config_and_callback_capture() -> None:
    """Verify tags, metadata, and node spans propagate through graph execution."""
    collector = InMemoryTraceCollector()
    graph = build_traced_graph()
    config = {
        "run_name": "rag-offline-demo",
        "tags": ["env:test", "module:14"],
        "metadata": {"tenant_id": "acme", "release": "1.0.0"},
        "callbacks": [collector],
    }

    result = graph.invoke(
        {"question": "How does LangSmith tracing work?"},
        config=config,
    )

    assert "LANGSMITH_TRACING=true" in result["answer"]
    names = [s.name for s in collector.spans]
    assert "retrieve" in names
    assert "draft" in names

    # Tags and metadata must propagate to child node spans
    retrieve_span = next(s for s in collector.spans if s.name == "retrieve")
    assert "env:test" in retrieve_span.tags
    assert retrieve_span.metadata.get("tenant_id") == "acme"
    assert retrieve_span.error is None


def test_resolve_tracing_env_uses_modern_vars() -> None:
    """Confirm helper inspects LANGSMITH_* variables (not deprecated LANGCHAIN_*)."""
    cfg = resolve_tracing_env(
        {
            "LANGSMITH_TRACING": "true",
            "LANGSMITH_PROJECT": "support-agent-prod",
            "LANGSMITH_API_KEY": "redacted-placeholder",
        }
    )
    assert cfg == {
        "tracing": "true",
        "project": "support-agent-prod",
        "has_api_key": "true",
    }

    legacy_only = resolve_tracing_env({"LANGCHAIN_TRACING_V2": "true"})
    assert legacy_only["tracing"] == "false"


def main() -> None:
    """Run all offline tracing checks."""
    tests = [
        test_tracing_config_and_callback_capture,
        test_resolve_tracing_env_uses_modern_vars,
    ]
    for fn in tests:
        fn()
        print(f"PASS: {fn.__name__}")
    print(f"All {len(tests)} tracing checks passed.")


if __name__ == "__main__":
    main()

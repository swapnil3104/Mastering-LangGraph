"""Offline performance monitoring and token/latency budget checks for LangGraph.

Instruments each graph node with ``time.perf_counter``, tracks simulated token
and USD cost usage, computes p95 latency, and enforces SLA budget assertions
with zero external API calls.

Run:
    python 14-testing-and-observability/08-performance-monitoring/code/01_performance_monitoring.py
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Any
from typing_extensions import TypedDict

from langgraph.graph import END, START, StateGraph


# Example per-1M-token pricing map for offline cost estimation (USD)
PRICING_PER_1M: dict[str, tuple[float, float]] = {
    "demo-fast": (0.15, 0.60),
    "demo-pro": (2.50, 10.00),
}


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    """Compute estimated USD cost from token counts and pricing table."""
    in_price, out_price = PRICING_PER_1M[model]
    return (input_tokens * in_price + output_tokens * out_price) / 1_000_000.0


@dataclass
class NodeMetric:
    """Single node execution telemetry record."""

    node: str
    latency_ms: float
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0


@dataclass
class RunTelemetry:
    """Aggregated run-level telemetry and budget checker."""

    records: list[NodeMetric] = field(default_factory=list)

    @property
    def total_latency_ms(self) -> float:
        return sum(r.latency_ms for r in self.records)

    @property
    def total_tokens(self) -> int:
        return sum(r.input_tokens + r.output_tokens for r in self.records)

    @property
    def total_cost_usd(self) -> float:
        return sum(r.cost_usd for r in self.records)


def percentile(values: list[float], pct: float) -> float:
    """Compute nearest-rank percentile for non-empty latency samples."""
    if not values:
        raise ValueError("Cannot compute percentile of empty list")
    ordered = sorted(values)
    rank = max(1, math.ceil((pct / 100.0) * len(ordered)))
    return ordered[rank - 1]


class PerfState(TypedDict, total=False):
    """State carried through the monitored workflow."""

    prompt: str
    context: str
    response: str


def build_monitored_graph(telemetry: RunTelemetry):
    """Build a workflow whose nodes record latency, tokens, and cost metrics."""

    def retrieve(state: PerfState) -> dict[str, Any]:
        start = time.perf_counter()
        ctx = f"Context for: {state['prompt']}"
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        telemetry.records.append(NodeMetric(node="retrieve", latency_ms=elapsed_ms))
        return {"context": ctx}

    def generate(state: PerfState) -> dict[str, Any]:
        start = time.perf_counter()
        in_tok = max(10, len(state.get("context", "").split()) * 4)
        out_tok = 40
        cost = estimate_cost_usd("demo-fast", in_tok, out_tok)
        reply = f"Answer grounded in [{state.get('context', '')}]"
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        telemetry.records.append(
            NodeMetric(
                node="generate",
                latency_ms=elapsed_ms,
                input_tokens=in_tok,
                output_tokens=out_tok,
                cost_usd=cost,
            )
        )
        return {"response": reply}

    builder = StateGraph(PerfState)
    builder.add_node("retrieve", retrieve)
    builder.add_node("generate", generate)
    builder.add_edge(START, "retrieve")
    builder.add_edge("retrieve", "generate")
    builder.add_edge("generate", END)
    return builder.compile()


def test_budget_enforcement_and_p95() -> None:
    """Execute multiple runs and validate latency, token, and cost budgets."""
    sample_latencies: list[float] = []
    max_tokens_budget = 250
    max_cost_budget = 0.001

    for idx in range(5):
        telemetry = RunTelemetry()
        graph = build_monitored_graph(telemetry)
        result = graph.invoke({"prompt": f"Summarize release notes batch {idx}"})

        assert "Answer grounded" in result["response"]
        assert telemetry.total_tokens <= max_tokens_budget
        assert telemetry.total_cost_usd <= max_cost_budget
        assert len(telemetry.records) == 2
        sample_latencies.append(telemetry.total_latency_ms)

    p95 = percentile(sample_latencies, 95)
    assert p95 >= min(sample_latencies)
    assert p95 <= max(sample_latencies)
    print(f"Observed p95 latency: {p95:.3f} ms across {len(sample_latencies)} runs")


def main() -> None:
    """Run offline performance monitoring checks."""
    test_budget_enforcement_and_p95()
    print("PASS: test_budget_enforcement_and_p95")
    assert estimate_cost_usd("demo-pro", 1_000_000, 1_000_000) == 12.50
    print("PASS: cost estimation formula verified")


if __name__ == "__main__":
    main()

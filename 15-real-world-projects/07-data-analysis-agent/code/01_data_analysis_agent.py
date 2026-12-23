"""Offline-runnable Data Analysis Agent capstone using LangGraph >= 1.0.0.

Demonstrates:
- Schema profiling constrained by immutable ``context_schema`` (``allowed_tables``, ``max_rows``).
- Safe structured ``QuerySpec`` + strict allowlist validator (zero ``eval``/``exec``).
- Bounded self-correction repair loop (recovers from an intentionally bad column name).
- Deterministic grouped aggregation, statistical outlier detection, and ASCII chart.
- ``RetryPolicy`` on query execution and ``InMemorySaver`` checkpointing.

No API keys, pandas, or network access required.
Run:
    pip install "langgraph>=1.0.0"
    python 15-real-world-projects/07-data-analysis-agent/code/01_data_analysis_agent.py
"""

from __future__ import annotations

import math
import operator
from dataclasses import dataclass
from typing import Annotated, Any, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command, RetryPolicy

AggFunc = Literal["sum", "avg", "count", "max"]
ALLOWED_AGGS: set[str] = {"sum", "avg", "count", "max"}


@dataclass(frozen=True)
class AnalysisContext:
    allowed_tables: tuple[str, ...]
    max_rows: int = 1000


class QuerySpec(TypedDict):
    table: str
    group_by: str
    metric: str
    agg: AggFunc


class AnalysisState(TypedDict):
    question: str
    requested_table: str
    schema_summary: dict[str, dict[str, Any]]
    query_spec: QuerySpec
    validation_errors: list[str]
    attempts: int
    max_attempts: int
    simulate_bad_column_once: bool
    result_rows: list[dict[str, Any]]
    rows_scanned: int
    anomalies: list[str]
    chart_ascii: str
    summary: str
    failed: bool
    audit_log: Annotated[list[str], operator.add]


TABLES: dict[str, list[dict[str, Any]]] = {
    "sales": [
        {"region": "North", "quarter": "Q1", "revenue": 180.0},
        {"region": "North", "quarter": "Q2", "revenue": 140.0},
        {"region": "South", "quarter": "Q1", "revenue": 210.0},
        {"region": "West", "quarter": "Q1", "revenue": 190.0},
        {"region": "Enterprise", "quarter": "Q1", "revenue": 450.0},
        {"region": "Enterprise", "quarter": "Q2", "revenue": 500.0},
    ],
    # Restricted table used to prove ACL blocking via context_schema.
    "payroll": [
        {"department": "Eng", "salary": 250000.0},
    ],
}


def profile_schema(state: AnalysisState, runtime: Runtime[AnalysisContext]) -> dict[str, Any]:
    """Expose metadata ONLY for tables permitted by AnalysisContext."""
    summary: dict[str, dict[str, Any]] = {}
    for table in runtime.context.allowed_tables:
        rows = TABLES.get(table, [])
        if not rows:
            continue
        col_types = {
            k: ("num" if isinstance(v, (int, float)) else "str")
            for k, v in rows[0].items()
        }
        summary[table] = {
            "columns": list(rows[0].keys()),
            "types": col_types,
            "row_count": len(rows),
        }
    return {
        "schema_summary": summary,
        "audit_log": [f"profile_schema: exposed tables={list(summary.keys())}"],
    }


def plan_query(state: AnalysisState) -> dict[str, Any]:
    """Produce or repair a structured QuerySpec from the question and schema."""
    attempt = state["attempts"] + 1
    table = state["requested_table"] or "sales"
    # Intentionally emit a hallucinated column 'rev' on attempt 1 to demonstrate self-repair.
    if state["simulate_bad_column_once"] and attempt == 1:
        metric = "rev"
    else:
        metric = "revenue"

    spec: QuerySpec = {
        "table": table,
        "group_by": "region",
        "metric": metric,
        "agg": "sum",
    }
    return {
        "query_spec": spec,
        "attempts": attempt,
        "audit_log": [f"plan_query (attempt={attempt}): table={table} metric={metric}"],
    }


def validate_query(
    state: AnalysisState,
    runtime: Runtime[AnalysisContext],
) -> Command[Literal["plan_query", "execute_query", "report_failure"]]:
    """Validate table ACLs, column existence, metric types, and allowed aggregations."""
    spec = state["query_spec"]
    errors: list[str] = []

    if spec["table"] not in runtime.context.allowed_tables:
        errors.append(f"Table '{spec['table']}' is not permitted.")
        return Command(
            goto="report_failure",
            update={
                "validation_errors": errors,
                "failed": True,
                "audit_log": [f"validate_query: ACL blocked '{spec['table']}'"],
            },
        )

    schema = state["schema_summary"].get(spec["table"])
    if not schema:
        errors.append(f"Schema unavailable for table '{spec['table']}'.")
    else:
        cols = set(schema["columns"])
        if spec["group_by"] not in cols:
            errors.append(f"Unknown group_by column '{spec['group_by']}'.")
        if spec["metric"] not in cols:
            errors.append(f"Unknown metric column '{spec['metric']}'. Valid: {sorted(cols)}")
        if spec["agg"] not in ALLOWED_AGGS:
            errors.append(f"Disallowed agg '{spec['agg']}'.")
        elif spec["agg"] != "count" and spec["metric"] in schema["types"]:
            if schema["types"][spec["metric"]] != "num":
                errors.append(f"Column '{spec['metric']}' is not numeric for '{spec['agg']}'.")

    if not errors:
        return Command(
            goto="execute_query",
            update={"validation_errors": [], "audit_log": ["validate_query: passed"]},
        )
    if state["attempts"] < state["max_attempts"]:
        return Command(
            goto="plan_query",
            update={
                "validation_errors": errors,
                "audit_log": [f"validate_query: failed ({errors}) -> retry plan_query"],
            },
        )
    return Command(
        goto="report_failure",
        update={
            "validation_errors": errors,
            "failed": True,
            "audit_log": ["validate_query: exhausted attempts -> report_failure"],
        },
    )


def execute_query(state: AnalysisState, runtime: Runtime[AnalysisContext]) -> dict[str, Any]:
    """Execute validated structured aggregation safely over in-memory rows."""
    spec = state["query_spec"]
    rows = TABLES[spec["table"]][: runtime.context.max_rows]
    buckets: dict[str, list[float]] = {}
    for row in rows:
        key = str(row[spec["group_by"]])
        buckets.setdefault(key, []).append(float(row[spec["metric"]]))

    results: list[dict[str, Any]] = []
    for key, vals in buckets.items():
        if spec["agg"] == "sum":
            value = sum(vals)
        elif spec["agg"] == "avg":
            value = sum(vals) / len(vals)
        elif spec["agg"] == "max":
            value = max(vals)
        else:
            value = float(len(vals))
        results.append({spec["group_by"]: key, "value": round(value, 2)})

    results.sort(key=lambda r: r["value"], reverse=True)
    return {
        "result_rows": results,
        "rows_scanned": len(rows),
        "audit_log": [f"execute_query: scanned={len(rows)} groups={len(results)}"],
    }


def detect_insights(state: AnalysisState) -> dict[str, Any]:
    """Detect statistical outliers (> mean + 1.4*std) and build an ASCII bar chart."""
    rows = state["result_rows"]
    group_key = state["query_spec"]["group_by"]
    values = [r["value"] for r in rows]
    anomalies: list[str] = []

    if len(values) >= 3:
        mean = sum(values) / len(values)
        var = sum((v - mean) ** 2 for v in values) / len(values)
        std = math.sqrt(var)
        if std > 0:
            for r in rows:
                if r["value"] > mean + 1.4 * std:
                    anomalies.append(
                        f"{r[group_key]} ({r['value']:.2f}) is significantly above group mean ({mean:.2f})."
                    )

    max_val = max(values) if values else 1.0
    label_w = max((len(str(r[group_key])) for r in rows), default=6)
    bar_lines = [
        f"  {str(r[group_key]).ljust(label_w)} | {'#' * max(1, int(30 * r['value'] / max_val))} {r['value']:.2f}"
        for r in rows
    ]
    return {
        "anomalies": anomalies,
        "chart_ascii": "\n".join(bar_lines),
        "audit_log": [f"detect_insights: found {len(anomalies)} anomaly(ies)"],
    }


def summarize_report(state: AnalysisState) -> dict[str, Any]:
    group_key = state["query_spec"]["group_by"]
    rows_md = "\n".join(f"  - {r[group_key]}: {r['value']:.2f}" for r in state["result_rows"])
    anomaly_md = "\n".join(f"Anomaly: {a}" for a in state["anomalies"]) or "Anomaly: None detected."
    summary = (
        f"Question: {state['question']}\n"
        f"Attempts: {state['attempts']} | Rows Scanned: {state['rows_scanned']}\n"
        f"Results:\n{rows_md}\n"
        f"Chart:\n{state['chart_ascii']}\n"
        f"{anomaly_md}"
    )
    return {"summary": summary, "failed": False, "audit_log": ["summarize_report: done"]}


def report_failure(state: AnalysisState) -> dict[str, Any]:
    return {
        "summary": "Analysis blocked/failed: " + "; ".join(state["validation_errors"]),
        "failed": True,
        "audit_log": ["report_failure: emitted safe error"],
    }


def build_analysis_graph() -> Any:
    builder = StateGraph(AnalysisState, context_schema=AnalysisContext)
    builder.add_node("profile_schema", profile_schema)
    builder.add_node("plan_query", plan_query)
    builder.add_node("validate_query", validate_query)
    builder.add_node(
        "execute_query",
        execute_query,
        retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.1),
    )
    builder.add_node("detect_insights", detect_insights)
    builder.add_node("summarize_report", summarize_report)
    builder.add_node("report_failure", report_failure)

    builder.add_edge(START, "profile_schema")
    builder.add_edge("profile_schema", "plan_query")
    builder.add_edge("plan_query", "validate_query")
    builder.add_edge("execute_query", "detect_insights")
    builder.add_edge("detect_insights", "summarize_report")
    builder.add_edge("summarize_report", END)
    builder.add_edge("report_failure", END)

    return builder.compile(checkpointer=InMemorySaver())


def make_input(question: str, *, requested_table: str = "sales", simulate_bad_column_once: bool = False) -> AnalysisState:
    return {
        "question": question,
        "requested_table": requested_table,
        "schema_summary": {},
        "query_spec": {"table": "sales", "group_by": "region", "metric": "revenue", "agg": "sum"},
        "validation_errors": [],
        "attempts": 0,
        "max_attempts": 2,
        "simulate_bad_column_once": simulate_bad_column_once,
        "result_rows": [],
        "rows_scanned": 0,
        "anomalies": [],
        "chart_ascii": "",
        "summary": "",
        "failed": False,
        "audit_log": [],
    }


def main() -> None:
    graph = build_analysis_graph()
    ctx = AnalysisContext(allowed_tables=("sales",), max_rows=500)

    # S1: Simulated bad column 'rev' caught by validator and self-repaired to 'revenue'.
    res = graph.invoke(
        make_input("Total revenue by region?", simulate_bad_column_once=True),
        config={"configurable": {"thread_id": "analysis-1"}},
        context=ctx,
    )
    print("=== Data Analysis Report ===")
    print(res["summary"])
    assert res["failed"] is False
    assert res["attempts"] == 2, "Expected validator repair loop to trigger once"
    assert res["result_rows"][0]["region"] == "Enterprise"
    assert res["result_rows"][0]["value"] == 950.0
    assert len(res["anomalies"]) == 1 and "Enterprise" in res["anomalies"][0]

    # S2: Restricted table 'payroll' is blocked immediately by ACL validator.
    blocked = graph.invoke(
        make_input("Show salaries", requested_table="payroll"),
        config={"configurable": {"thread_id": "analysis-2"}},
        context=ctx,
    )
    print("[ACL Check]", blocked["summary"])
    assert blocked["failed"] is True
    assert "not permitted" in blocked["summary"]
    print("All assertions passed.")


if __name__ == "__main__":
    main()

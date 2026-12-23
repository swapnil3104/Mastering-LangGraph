# 07 — Data Analysis Agent

> Part of [15 — Real-World Projects](../README.md).

## Overview

A safe, auditable **Data Analysis Agent** built with LangGraph that translates natural-language business questions into structured, **allowlist-validated query specs** (zero unsafe `eval()`/`exec()`!), executes aggregations over in-memory tabular datasets, detects statistical anomalies/outliers, runs a bounded **validate → repair** self-correction loop when an invalid column or operator is generated, and produces an executive summary with an ASCII bar chart.

## Learning Objectives

- Enforce schema-grounded query generation using a dedicated `profile_schema` step and immutable `context_schema` safety limits (`allowed_tables`, `max_rows`).
- Replace unsafe dynamic Python/SQL execution with a strictly validated structured query spec (`table`, `group_by`, `metric`, `agg`, `filters`).
- Build a bounded **self-correction repair loop** when query validation catches bad column names or disallowed operations.
- Compute deterministic statistical insights (totals, top group, z-score/IQR-style anomaly flag) and render a concise ASCII chart.

## Prerequisites

- Familiarity with `StateGraph`, `Command`, `context_schema`, `Runtime`, and `RetryPolicy`.
- Python 3.10+ and `langgraph>=1.0.0` (only needed to run the script; no API keys, pandas, or network required).

## Concepts & Patterns Used

- **Schema Profiling First:** Always inspect real column names, types, and row counts before planning a query.
- **Allowlist Safety Gate:** Rejects unauthorized tables, unknown columns, invalid aggregations, and unsafe filter operators before touching data.
- **Bounded Repair Loop:** Validation error messages feed straight back into `plan_query` (capped at `max_attempts`) so minor schema mistakes self-heal.
- **Deterministic Computation:** All sums, averages, and anomaly detections run in plain Python—never asking an LLM to do arithmetic.

## Project Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Full safe NL-to-analysis blueprint, Mermaid diagram, production SQL safety notes, and interview Q&A |
| [code/01_data_analysis_agent.py](./code/01_data_analysis_agent.py) | Offline-runnable tabular analyst with query validation, repair loop, anomaly detection, and ASCII chart |
| [references.md](./references.md) | Curated official LangGraph docs and v1 migration notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to understand why structured query specs beat free-form `eval()`/`exec()`.
2. Walk through [code/01_data_analysis_agent.py](./code/01_data_analysis_agent.py), focusing on the intentional invalid-column repair scenario.
3. Run the script locally and verify the grouped totals, anomaly detection, ASCII chart, and assertions.

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 15-real-world-projects/07-data-analysis-agent/code/01_data_analysis_agent.py
```

## Expected Outcomes

- Profiles the `sales` dataset schema and enforces `allowed_tables` / `max_rows` from `AnalysisContext`.
- Catches an intentionally hallucinated column name (`rev`) on attempt 1, repairs it to the real column (`revenue`) on attempt 2, executes safely, flags an outlier region, and prints an ASCII bar chart + executive summary.

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

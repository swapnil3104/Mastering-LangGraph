# Notes — Data Analysis Agent

> Module: **15 — Real-World Projects** | Project: **07 — Data Analysis Agent**

## 1. Introduction

Business stakeholders constantly ask ad-hoc questions over tables (*"What is total revenue by region, and which region looks anomalous?"*). A naive LLM agent either guesses arithmetic in prose (wrong numbers!) or executes raw LLM-generated Python via `exec()` (catastrophic security risk!). A production **Data Analysis Agent** separates **planning** from **validated, deterministic execution**, pairing schema grounding with a self-correction repair loop.

## 2. Problem Statement & Scope

**Problem:** Answer natural-language analytical questions over tabular datasets accurately and safely—preventing SQL/code injection, unauthorized table reads, hallucinated column names, and LLM math errors—while automatically repairing recoverable schema mistakes.

**In Scope:**
- Automatic schema profiling (column names, inferred types, row count) bounded by `context_schema`.
- Structured query specification generation (`table`, `group_by`, `metric`, `agg`, `filter_eq`).
- Strict allowlist validator rejecting disallowed tables, missing columns, and unsupported aggregations.
- Bounded self-correction loop (`attempts <= max_attempts`) passing structured validator feedback back to `plan_query`.
- Deterministic grouped aggregation engine (`sum`, `avg`, `count`, `max`).
- Statistical outlier/anomaly detection and ASCII horizontal bar chart rendering.
- Executive summary assembly citing computed values directly.

**Out of Scope (offline capstone):**
- Live Postgres/Snowflake warehouse drivers, multi-table SQL joins, and Plotly/browser rendering.

## 3. Why LangGraph Fits

- **Safe Plan → Validate → Repair Cycle:** Invalid generated specs loop cleanly back to `plan_query` with exact error feedback instead of crashing the API.
- **Immutable Guardrails (`context_schema`):** Allowed tables and max scan rows live in `AnalysisContext` (`Runtime`), inaccessible to user prompts.
- **Reliable Retries (`RetryPolicy`):** Transient database connection timeouts on `execute_query` retry cleanly without re-running schema profiling or query planning.

## 4. Core Concepts & State Schema Design

- **`AnalysisContext` (immutable `dataclass`):**
  - `allowed_tables: tuple[str, ...]`
  - `max_rows: int`
- **`QuerySpec` (`TypedDict`):**
  - `table: str`
  - `group_by: str`
  - `metric: str`
  - `agg: Literal["sum", "avg", "count", "max"]`
  - `filter_col: str | None`
  - `filter_val: str | None`
- **`AnalysisState` (`TypedDict`):**
  - `question`: user NL question.
  - `schema_summary`: `{table: {"columns": [...], "types": {...}, "row_count": int}}`.
  - `query_spec`: current candidate `QuerySpec`.
  - `validation_errors`: list of concrete validator messages.
  - `attempts` / `max_attempts`: repair loop counters.
  - `simulate_bad_column_once`: test hook to demonstrate repair recovery.
  - `result_rows`: aggregated `list[dict[str, Any]]`.
  - `anomalies`: detected outlier notes.
  - `chart_ascii`: formatted ASCII bar chart.
  - `summary`: executive Markdown report.
  - `audit_log`: `Annotated[list[str], operator.add]`.

## 5. How It Works Internally

1. **`profile_schema`:** Inspects only tables permitted by `runtime.context.allowed_tables`, recording column names, inferred types (`str`, `num`), and row counts.
2. **`plan_query`:** Produces a `QuerySpec` from the question and `schema_summary`. If `validation_errors` exist from a prior attempt, repairs the offending field (e.g., mapping `"rev"` → `"revenue"`).
3. **`validate_query`:** Deterministically checks:
   - `table in runtime.context.allowed_tables`
   - `group_by` and `metric` exist in the table's real columns
   - `agg in {"sum", "avg", "count", "max"}`
   - `metric` is numeric when `agg` is `sum`/`avg`/`max`
   - If invalid and `attempts < max_attempts` → `Command(goto="plan_query")`.
   - If invalid and exhausted → `Command(goto="report_failure")`.
   - If valid → `Command(goto="execute_query")`.
4. **`execute_query`:** Scans up to `runtime.context.max_rows` rows, applies optional equality filter, computes exact grouped aggregations, and sorts descending.
5. **`detect_insights`:** Computes mean and population standard deviation across group values, flags any group exceeding `mean + 1.5 * std` as an upward anomaly, and builds a proportional ASCII bar chart.
6. **`summarize_report`:** Composes the executive summary directly from computed Python values, anomaly notes, and chart.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START([START]) --> PROF["profile_schema<br/>(Allowed tables only)"]
    PROF --> PLAN["plan_query<br/>(Structured QuerySpec)"]
    PLAN --> VAL["validate_query<br/>(Allowlist + types check)"]
    VAL -->|"Invalid & attempts < max"| PLAN
    VAL -->|"Invalid & exhausted"| FAIL["report_failure<br/>(Safe error report)"]
    VAL -->|"Valid"| EXEC["execute_query<br/>(Deterministic aggs, max_rows)"]
    EXEC --> INS["detect_insights<br/>(Outliers + ASCII chart)"]
    INS --> SUM["summarize_report<br/>(Executive summary)"]
    FAIL --> END([END])
    SUM --> END
```

## 7. Important APIs, Classes, Methods, and Parameters

| API | Module | Role in This Project |
| :--- | :--- | :--- |
| `StateGraph(AnalysisState, context_schema=AnalysisContext)` | `langgraph.graph` | Declares analysis state and immutable table/row guardrails |
| `Runtime[AnalysisContext]` | `langgraph.runtime` | Provides `allowed_tables` and `max_rows` safely to nodes |
| `Command(goto=..., update=...)` | `langgraph.types` | Routes validation passes, repairs, and exhausted failures |
| `RetryPolicy` | `langgraph.types` | Handles transient DB errors on `execute_query` |
| `InMemorySaver` | `langgraph.checkpoint.memory` | Checkpoints query specs, results, and repair attempts |

## 8. Syntax & Code Explanations

**Never Execute Raw LLM Strings (`eval`/`exec`):**
```python
ALLOWED_AGGS = {"sum", "avg", "count", "max"}
if spec["agg"] not in ALLOWED_AGGS:
    errors.append(f"Disallowed aggregation '{spec['agg']}'")
```
Using a structured `QuerySpec` + strict allowlist guarantees zero code execution vulnerabilities and eliminates SQL injection completely.

## 9. Step-by-Step Implementation

1. Define `AnalysisContext`, `QuerySpec`, and `AnalysisState`.
2. Create mock tabular datasets (`sales` and a restricted `payroll` table to prove ACL blocking!).
3. Implement `profile_schema` exposing only `allowed_tables`.
4. Implement `plan_query` (incorporating validation feedback on retries).
5. Implement `validate_query` enforcing table, column, type, and aggregation allowlists.
6. Implement `execute_query`, `detect_insights` (z-score/threshold outlier + ASCII chart), `summarize_report`, and `report_failure`.
7. Compile with `InMemorySaver()` and test (a) valid question with simulated bad-column repair and (b) attempt to access restricted table `payroll`.

## 10. Practical Architecture Code (`langgraph>=1.0.0`)

See [code/01_data_analysis_agent.py](./code/01_data_analysis_agent.py). It verifies schema-grounded repair, exact arithmetic, anomaly detection, ASCII visualization, and blocking of restricted tables.

## 11. Expected Output

> **Note:** `langgraph` is not preinstalled in this audit environment; output below is **illustrative** of running `code/01_data_analysis_agent.py` with `langgraph>=1.0.0`.

```text
=== Data Analysis Report ===
Question: Total revenue by region?
Attempts: 2 | Rows Scanned: 6
Results:
  - Enterprise: 950.00
  - North: 320.00
  - South: 210.00
  - West: 190.00
Chart:
  Enterprise | ############################## 950.00
  North      | ########## 320.00
  South      | ###### 210.00
  West       | ###### 190.00
Anomaly: Enterprise (950.00) is significantly above group mean (417.50).
[ACL Check] Blocked restricted table 'payroll' cleanly.
All assertions passed.
```

## 12. Real-World Production Deployment Considerations

- **Read-Only Warehouse Role:** When backing `execute_query` with real SQL (Postgres/BigQuery/Snowflake), use a **read-only DB user**, parameterized queries, statement timeouts, and cost/bytes-scanned caps (`maximum_bytes_billed`).
- **Semantic Layer / Metric Definitions:** Store canonical metric definitions (e.g., *"net revenue excludes refunded orders"*) in YAML/dbt metadata so the planner doesn't invent inconsistent formulas.
- **Data Privacy:** Mask or omit PII columns from `profile_schema` and query outputs; enforce row-level security (RLS) per tenant.
- **Result Truncation:** Never dump 50,000 rows into an LLM context window—summarize top-N rows + totals/percentiles and expose a CSV download link for full extracts.

## 13. Advantages & Limitations

**Advantages:**
- Immune to SQL injection and `exec()` code execution exploits.
- Exact, reproducible arithmetic computed in Python/SQL rather than LLM prose.
- Self-heals minor column-naming errors automatically via bounded repair.

**Limitations:**
- Structured `QuerySpec` handles single-table filter+group-by cleanly; complex window functions, CTEs, or multi-table joins require a richer AST (like SQLGlot-validated SQL).
- Simple mean + 1.5σ outlier detection can be noisy on small group counts (e.g., N = 3–4).

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Running LLM-generated Python via `exec()` | Arbitrary code execution / host compromise | Use validated structured `QuerySpec` or sandboxed microVMs |
| Passing restricted table schemas into `plan_query` | Data leakage via schema/error messages | Filter `allowed_tables` inside `profile_schema` first |
| Asking the LLM to sum numbers returned from a tool | Subtle rounding or arithmetic hallucinations | Compute totals/ratios/deltas in Python and template into summary |
| Retrying validation errors forever | `GraphRecursionError` | Cap `attempts <= max_attempts` and exit via `report_failure` |

## 15. Best Practices

- Show the exact executed query spec (`table`, `group_by`, `metric`, `agg`) alongside every answer so analysts can verify assumptions.
- Always cap row scans and query timeouts via `context_schema`.
- Include units, sample size (`N`), and any active filters in the executive summary.

## 16. Comparison with Alternative Designs

| Dimension | Raw `exec()` Code Interpreter | Text-to-SQL (Unvalidated) | Validated `QuerySpec` Graph |
| :--- | :--- | :--- | :--- |
| Security risk | Very high (needs microVM) | Medium–High (SQLi / DoS) | Very low (strict allowlist) |
| Arithmetic accuracy | High | High | High (deterministic engine) |
| Expressiveness | Highest | High | Moderate (extensible via SQLGlot) |
| Self-correction | Stack-trace retries | DB error retries | Clean structured validator feedback |

## 17. Key Takeaways

- Never let an LLM perform final math or execute unvalidated strings.
- Put table ACLs and row limits in immutable `context_schema`.
- Validate first, repair within bounds, and always display the executed query specification.

## 18. Interview Questions & Answers

**Q1. Why is a structured `QuerySpec` with an allowlist validator safer than Text-to-SQL even against a read-only database?**
Even read-only SQL can cause expensive Cartesian-join DoS queries, bypass application-level column masking, or leak schema information via error-based probing. An explicit `QuerySpec` allowlist guarantees only approved tables, columns, filters, and bounded aggregations ever execute.

**Q2. How would you scale this design to support multi-table joins and window functions?**
Keep the exact same LangGraph topology (`profile_schema → plan → validate → execute → insights → summarize`), swap `QuerySpec` for parameterized SQL generated against a semantic layer, parse/validate the AST with **SQLGlot** (ensuring `SELECT`-only, allowlisted tables, forced `LIMIT`), and execute with a read-only warehouse role + query timeout.

**Q3. How do you ensure the final executive summary never misreports a number?**
Format computed metrics directly from `result_rows` inside deterministic Python templates, or run a post-summary number-matching check verifying every numeric figure in the LLM prose matches a value in `result_rows` within rounding tolerance.

**Q4. What belongs in `AnalysisContext` vs. `AnalysisState`?**
`AnalysisContext` holds immutable authorization & cost caps (`allowed_tables`, `max_rows`, `user_role`, DB connection pool). `AnalysisState` holds mutable per-question workflow artifacts (`question`, `query_spec`, `validation_errors`, `result_rows`, `anomalies`).

**Q5. Why attach `RetryPolicy` specifically to `execute_query` rather than the entire graph?**
Validation errors are deterministic and should go through the `plan_query` repair loop—not blind retries. Network blips or warehouse deadlocks happen in `execute_query`, where automatic exponential backoff recovers cleanly without regenerating the plan.

## 19. Official Documentation & References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API (`Command`, `context_schema`, `RetryPolicy`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

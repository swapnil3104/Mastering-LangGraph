# Notes — Parallel Execution

> Module: **04 — Workflows & Control Flow** | Subtopic: **04 — Parallel Execution**

---

## 1. Introduction

In many AI and backend workflows, a single input triggers several **independent** operations: checking safety policy, extracting keywords, computing readability, and scoring sentiment; or querying a vector DB, SQL database, and web API simultaneously. Running those steps sequentially sums their latencies (`t1 + t2 + t3 + t4`), even though none depends on another's result.

**Parallel execution** in LangGraph lets you fan out from one node to multiple nodes within the **same Pregel superstep**, so total step latency drops toward `max(t1, t2, t3, t4)` while preserving deterministic, conflict-free state merging via **reducers**.

---

## 2. What Is the Concept?

In LangGraph, **static fan-out** occurs whenever a single node (or `START`) has multiple outgoing static edges—or when a conditional edge returns a list of target nodes:

```python
builder.add_edge("prepare", "check_sentiment")
builder.add_edge("prepare", "check_readability")
builder.add_edge("prepare", "check_keywords")
builder.add_edge("prepare", "check_policy")
```

All four target nodes are scheduled together in the **next superstep**. Each receives the **same immutable snapshot** of state produced by `prepare`. None of them can see the others' updates while running. Once **all four** complete, LangGraph applies their returned updates via each channel's reducer, then triggers the downstream fan-in node (`aggregate_report`).

---

## 3. Why It Is Important

- **Lower end-to-end latency:** Total time for concurrent I/O or LLM calls approaches the slowest branch rather than the sum of all branches.
- **Sectioning & Voting:** Implements the **Parallelization** workflow pattern—either splitting work into distinct aspects (*sectioning*) or running multiple evaluators for consensus (*voting*).
- **Strict isolation & determinism:** Because concurrent nodes read the same snapshot and merge through pure reducers, parallel execution avoids classic shared-memory race conditions.
- **Fail-fast conflict detection:** If two parallel nodes accidentally write to a plain overwrite (`LastValue`) key, LangGraph explicitly raises `InvalidUpdateError` instead of silently losing data.

---

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **Fan-Out** | One node dispatching to two or more successor nodes in the same superstep. |
| **Fan-In (Join)** | One downstream node waiting for multiple upstream branches before running (`add_edge(["a", "b"], "join")`). |
| **Superstep Barrier** | Synchronization point at the end of a superstep where all parallel node updates are merged before successors run. |
| **Reducer** | Pure binary function `(existing_value, new_update) -> merged_value` attached via `Annotated[T, reducer]`. |
| **`InvalidUpdateError`** | Runtime error raised when two or more nodes in the same superstep write to a channel that has **no** reducer (`LastValue`). |
| **Disjoint Keys** | Strategy where each parallel branch writes only to its own dedicated state key (e.g. `sentiment_score`, `policy_flags`). |
| **Sectioning vs Voting** | *Sectioning* splits one task into independent sub-checks; *voting* runs multiple checks on the same task to aggregate consensus. |

---

## 5. How It Works Internally

LangGraph's Pregel execution engine executes parallel branches atomically per superstep:

1. **Superstep 1 (`prepare`):** Runs and commits normalized text to state. Outgoing edges to `check_sentiment`, `check_readability`, `check_keywords`, and `check_policy` enqueue all four nodes.
2. **Superstep 2 (Parallel Execution):**
   - All four nodes execute against the **exact same state snapshot** from the end of Superstep 1.
   - Sync nodes run across a thread pool; async nodes (`async def`) run concurrently via `asyncio`.
   - Their returned partial dicts are collected in a deterministic channel buffer.
3. **State Merge Phase (End of Superstep 2):**
   - For each key updated in this superstep:
     - If the key uses `LastValue` (no reducer) and **more than one** node wrote it → raises `InvalidUpdateError: At key '<k>': Can receive only one value per step`.
     - If the key has a reducer `Annotated[T, reducer_fn]`, LangGraph folds each update sequentially into the existing value using `reducer_fn`.
4. **Superstep 3 (`aggregate_report`):** Runs once with the merged results of all four branches.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> P["prepare_text"]
    P --> B1["check_sentiment"]
    P --> B2["check_readability"]
    P --> B3["check_keywords"]
    P --> B4["check_policy"]
    B1 & B2 & B3 & B4 -->|"Reducer merge barrier"| AGG["aggregate_report"]
    AGG --> E(["END"])
```

Note that `B1`–`B4` never communicate directly with each other—they read the output of `prepare_text`, emit partial updates into reducer-backed or disjoint channels, and synchronize cleanly at `aggregate_report`.

---

## 7. Important APIs, Classes, Methods & Parameters

### Built-In & Standard Reducers
```python
import operator
from typing import Annotated, TypedDict

def merge_dicts(left: dict[str, object], right: dict[str, object]) -> dict[str, object]:
    """Pure, non-mutating dict merge reducer for parallel branch outputs."""
    return {**left, **right}

class AnalysisState(TypedDict):
    raw_text: str
    cleaned_text: str
    # Reducer: collects warnings from multiple branches safely.
    warnings: Annotated[list[str], operator.add]
    # Custom reducer: merges per-branch metric dicts without mutating inputs.
    metrics: Annotated[dict[str, object], merge_dicts]
    # Reducer: records which nodes ran.
    trace: Annotated[list[str], operator.add]
    # Disjoint scalar key written ONLY by aggregate_report.
    final_summary: str
```

### Static Fan-Out and Fan-In Wiring
```python
# Fan-out: one source -> many targets (run in the same superstep)
for worker in ("check_sentiment", "check_readability", "check_keywords", "check_policy"):
    builder.add_edge("prepare_text", worker)

# Fan-in: many sources -> one aggregator
builder.add_edge(
    ["check_sentiment", "check_readability", "check_keywords", "check_policy"],
    "aggregate_report",
)
```

---

## 8. Syntax & Code Explanations

### Two Safe Ways to Write State in Parallel Branches

1. **Disjoint keys** (no reducer needed):
   - Branch A writes `{"sentiment": "positive"}`.
   - Branch B writes `{"readability_score": 82.0}`.
   - Because each key receives at most one update per superstep, `LastValue` works with zero conflicts.

2. **Shared keys with reducers** (required whenever 2+ branches write the same key):
   - Branch A writes `{"warnings": ["all_caps"], "metrics": {"sentiment": "positive"}}`.
   - Branch B writes `{"warnings": ["contains_pii"], "metrics": {"readability": 64.5}}`.
   - `operator.add` concatenates `warnings`, and `merge_dicts` merges `metrics` safely.

### Why Reducers Must Be Pure and Associative
Never mutate `left` in place inside a custom reducer (`left.update(right); return left`). Always return a new container (`{**left, **right}` or `left + right`). Otherwise, checkpoint snapshots and replay history can become corrupted.

---

## 9. Step-by-Step Implementation

1. **Identify independent tasks** that share an input snapshot and have no data dependency on one another.
2. **Design state keys carefully:** Give single-owner outputs dedicated keys, and attach pure reducers (`operator.add`, `merge_dicts`, etc.) to every key written by 2+ parallel branches.
3. **Implement each branch node** so it reads the prepared input and returns only its own updates.
4. **Wire static fan-out** (`prepare -> branch_i`) and **fan-in** (`add_edge([...], "aggregate")`).
5. **Handle deterministic ordering inside the aggregator:** If order of merged items matters (e.g., for testing or prompts), sort them in the reducer or aggregator rather than relying on thread completion timing.
6. **Verify conflict safety** by running `invoke()` and asserting all expected keys and warnings are present.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

See the full runnable offline example in [code/01_parallel_execution.py](./code/01_parallel_execution.py). It analyzes a document simultaneously across four branches (`check_sentiment`, `check_readability`, `check_keywords`, `check_policy`), merges findings using `operator.add` and a pure `merge_dicts` reducer, and builds a deterministic report.

---

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in the audit environment; run `python code/01_parallel_execution.py` with `langgraph>=1.0.0` to observe live output).

```text
=== Parallel Document Analysis Report ===
Metrics : {'avg_word_length': 5.64, 'keywords': ['api', 'docs', 'error', 'fast', 'reliable'], 'policy_passed': False, 'sentiment': 'positive', 'sentiment_score': 2, 'word_count': 11}
Warnings: ['contains_sensitive_term:secret', 'possible_email_detected']
Executed: ['prepare_text', 'check_keywords', 'check_policy', 'check_readability', 'check_sentiment', 'aggregate_report']

All assertions passed.
```

---

## 12. Real-World Applications

- **Parallel RAG retrieval:** Query vector store, BM25 keyword index, and SQL metadata store concurrently before reranking.
- **Guardrail & compliance suite:** Run PII check, toxicity check, prompt-injection scan, and tone scoring in parallel.
- **Multi-perspective LLM evaluation (voting):** Score a draft with 3 independent rubric nodes (accuracy, clarity, policy) and aggregate.
- **E-commerce checkout validation:** Check inventory, fraud risk, shipping eligibility, and coupon rules simultaneously.
- **Document enrichment:** Extract entities, summary, sentiment, and tags in one superstep.

---

## 13. Advantages & Limitations

### Advantages
- **Significant latency reduction** for I/O-bound and LLM-bound branches.
- **Zero manual thread/lock management:** Pregel supersteps and reducers guarantee thread-safe state updates.
- **Explicit conflict detection:** `InvalidUpdateError` catches accidental overwrites immediately.
- **Clean modularity:** Each parallel check is an independent node that can be added/removed without touching siblings.

### Limitations
- **Fixed branch count at compile time:** Static edges cannot spawn *N* workers for a runtime-length list (use `Send` in [09-send-api-and-map-reduce](../09-send-api-and-map-reduce/README.md)).
- **Straggler effect:** The superstep waits for the **slowest** branch before `aggregate_report` executes.
- **Duplicate/order considerations:** Non-commutative reducers can depend on node ordering; sort deterministically when order matters.
- **Shared failure blast radius:** Without per-branch error handling (`try/except` or retry policy), one failing branch can abort the superstep.

---

## 14. Common Mistakes & Troubleshooting

1. **`InvalidUpdateError: At key 'status': Can receive only one value per step`:**
   - Two parallel nodes both returned `{"status": "..."}` on a plain `str` field without a reducer. Fix by either removing the duplicate key from one node, using disjoint keys (`sentiment_status`, `policy_status`), or attaching a reducer (`Annotated[list[str], operator.add]`).
2. **Mutating state inside a custom reducer:**
   - `left.append(x)` or `left.update(right)` mutates prior checkpoint objects. Always construct and return a **new** list/dict (`left + right`, `{**left, **right}`).
3. **Forgetting to reset or handle missing initial values:**
   - Ensure reducer-backed keys are safe when initialized empty (`[]`, `{}`) or unset (LangGraph passes the default value for `list`/`dict` reducers).
4. **Assuming parallel branches can read each other's outputs:**
   - They run in the *same* superstep and only see state from the *previous* superstep. Anything that needs another branch's output belongs in `aggregate_report`.
5. **Non-deterministic assertions in tests:**
   - Don't assert exact list equality on parallel `trace` logs without sorting (`sorted(...)`), or compare `set(...)`.

---

## 15. Best Practices

- **Use disjoint keys** for single-owner outputs and **pure reducers** for shared accumulators (`warnings`, `metrics`, `results`).
- **Keep custom reducers small, pure, and non-mutating.**
- **Handle exceptions gracefully inside branches** when partial results are acceptable (e.g., returning a warning + `status="degraded"` rather than crashing all sibling results).
- **Sort aggregated output deterministically** inside `aggregate_report` so reports and unit tests are reproducible.
- **Use `async def` nodes** when running high-concurrency I/O/LLM calls under `ainvoke()`.

---

## 16. Comparison with Related Concepts

| Pattern | Branch Count | Execution Model | Use When |
| :--- | :--- | :--- | :--- |
| **Parallel Execution (static)** | Known at compile time | Same superstep fan-out | Independent fixed checks/retrievers |
| **Branching & Merging** | Asymmetric / conditional | Diamond & uneven-depth joins | Different branches have different lengths or optionality (see [05-branching-and-merging](../05-branching-and-merging/README.md)) |
| **Dynamic Map-Reduce (`Send`)** | Determined at runtime | Dynamic per-item worker fan-out | Processing variable-length lists (see [09-send-api-and-map-reduce](../09-send-api-and-map-reduce/README.md)) |
| **Sequential Workflow** | 1 | One node per superstep | Step *N+1* depends on step *N* |

---

## 17. Key Takeaways

- Multiple static edges from one node fan out into concurrent execution inside the **same Pregel superstep**.
- Concurrent writes to the same plain key raise `InvalidUpdateError`—use **disjoint keys** or **`Annotated[T, reducer]`**.
- Always write pure, non-mutating reducers (`{**left, **right}`, `left + right`).
- Use `builder.add_edge(["a", "b", "c"], "join")` to wait cleanly for all parallel branches before aggregating.
- For variable-length runtime fan-out, use `Send` (Topic 09).

---

## 18. Interview Questions & Answers

**Q1. Why does LangGraph raise `InvalidUpdateError` when two parallel nodes return `{"result": ...}`?**  
Because plain `TypedDict` fields default to a `LastValue` channel, which accepts at most one write per superstep to prevent silent lost updates or race conditions. Fix it by using disjoint keys or annotating the field with a reducer (`Annotated[list[str], operator.add]`).

**Q2. Can two nodes running in the same superstep read each other's newly written values?**  
No. Every node in a superstep executes against the immutable state snapshot from the *previous* superstep. Their updates are merged together at the superstep barrier and become visible only to downstream nodes in the next superstep.

**Q3. How do you merge dictionaries written by multiple parallel branches without causing `InvalidUpdateError`?**  
Attach a pure dictionary-merge reducer: `def merge_dicts(a: dict, b: dict) -> dict: return {**a, **b}` and annotate the state field as `metrics: Annotated[dict[str, object], merge_dicts]`.

**Q4. What is the difference between *sectioning* and *voting* in parallel workflows?**  
*Sectioning* decomposes a task into distinct subtasks (e.g., sentiment, policy, readability) running in parallel. *Voting* runs multiple redundant or diverse evaluators on the exact same task and aggregates their scores to improve reliability/consensus.

**Q5. When should you switch from static `add_edge` fan-out to `Send`?**  
Static fan-out requires knowing every branch node at compile time. Switch to `Send` when the number of parallel tasks depends on runtime data (e.g., fanning out one worker per retrieved document or search subquery).

**Q6. What happens if one parallel branch is much slower than the others?**  
The fan-in node waits for the slowest branch to complete before starting (*straggler effect*). In production, enforce timeouts per branch, cache slow dependencies, or add fallback handling so one slow call doesn't stall indefinitely.

---

## 19. Official Documentation & References

- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide — Parallelization](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

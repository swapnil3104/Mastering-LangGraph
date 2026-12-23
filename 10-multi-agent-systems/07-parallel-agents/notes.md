# ⚡ Parallel Agents in LangGraph

> **Module:** `10 — Multi-Agent Systems` | **Lesson:** `07 — Parallel Agents`  
> **Runtime Target:** `langgraph >= 1.0.0`, `langchain >= 1.0.0`, `python >= 3.11`  
> **Repository Path:** `10-multi-agent-systems/07-parallel-agents/notes.md`

---

## 1. Introduction

Running independent subtasks sequentially wastes massive wall-clock time. If you need to analyze 12 customer reviews, run 3 independent verification perspectives (security, performance, cost), or generate 5 localized drafts, executing them one by one multiplies total latency by `N`.

LangGraph's **Pregel-inspired Bulk Synchronous Parallel (BSP) runtime** executes nodes in the same superstep **concurrently**. Using **static fan-out edges** or **dynamic `Send()` map-reduce**, you can scale multi-agent throughput while keeping merges deterministic and race-free via **pure reducers**.

---

## 2. What Are Parallel Agents?

**Parallel Agents** execute **two or more independent specialist nodes or dynamic worker instances within the same superstep**, then merge their outputs into a single downstream **fan-in / synthesizer node**.

LangGraph provides **two parallelization patterns**:

1. **Static Fan-Out / Fan-In (Known Specialists):** Fixed edges from `START` (or `dispatcher`) to distinct nodes (`security_agent`, `perf_agent`, `cost_agent`), all converging on `synthesizer`.
2. **Dynamic Fan-Out with `Send()` (Map-Reduce):** A conditional edge function inspects runtime state (e.g., `subtasks: list[str]`) and returns `[Send("worker", {"subtask": t}) for t in subtasks]`. LangGraph spawns `N` parallel instances of `"worker"`, even when `N` is unknown at compile time!

---

## 3. Why It Is Important

- **Dramatic Latency Reduction:** Wall-clock time drops from `sum(t_i)` to approximately `max(t_i)` plus merge overhead.
- **Diverse Perspectives (Sectioning & Voting):** Run multiple specialized critics or models in parallel (e.g., legal, security, UX) and aggregate their findings.
- **Dynamic Scalability:** `Send()` handles 1 subtask or 25 subtasks with the exact same graph definition.
- **Deterministic Synchronization:** The downstream `synthesizer` runs **only after** all spawned workers finish their superstep, eliminating half-baked partial reads.

---

## 4. Core Concepts & Terminology

| Term | Meaning | LangGraph Primitive |
| :--- | :--- | :--- |
| **Superstep** | Discrete BSP execution wave where all active nodes run concurrently | Pregel runtime tick |
| **Static Fan-Out** | Fixed compile-time branches running together | Multiple `add_edge(src, dst_i)` calls |
| **Dynamic Fan-Out (`Send`)** | Runtime spawning of `N` worker invocations with isolated payloads | `from langgraph.types import Send` |
| **Fan-In / Join** | Downstream node waiting for all parallel branches to complete | `add_edge([dst_1, dst_2], "join")` or convergence edge |
| **Commutative / Pure Reducer** | Merge function handling concurrent writes without losing data | `Annotated[list[T], operator.add]` or deterministic sort reducer |
| **Map-Reduce** | Splitting input into items (`Send`), processing each, merging into final synthesis | `dispatch -> Send("worker") -> synthesizer` |
| **Straggler / Partial Failure** | One slow/failing branch threatening to stall or crash the entire fan-in | Per-worker timeout + structured `status="error"` output |

---

## 5. How It Works Internally

When LangGraph runs a `Send()` map-reduce superstep:

1. **Dispatch conditional edge** returns `list[Send]`, e.g., `[Send("analyze_item", {"item": x, "index": i}) for i, x in enumerate(items)]`.
2. **Isolated worker input:** Notice each `Send` payload can have its **own minimal `WorkerInput(TypedDict)`** — workers do not need to read the full parent state!
3. **Concurrent execution:** LangGraph executes all `Send` targets in the same superstep (respecting `max_concurrency` in `RunnableConfig` if set).
4. **Channel reduction:** Every worker returns `{"results": [worker_result]}`. Without a reducer on `results`, LangGraph raises `InvalidUpdateError: Can receive only one value per step`. With a reducer (`operator.add` or a pure sorted-merge reducer), LangGraph combines all outputs cleanly.
5. **Deterministic ordering tip:** Parallel completion order is *not* guaranteed when branches have varying I/O latency. Include an `index` or `key` inside each worker result and **sort deterministically** in the reducer or synthesizer!
6. **Fan-in (`synthesizer`):** Runs once all parallel workers commit their updates and produces the final aggregated response.

---

## 6. Architecture & Execution Flow

### Dynamic `Send()` Map-Reduce

```mermaid
flowchart LR
    START((START)) --> PLAN["Planner / Splitter\n(Produces N subtasks)"]
    PLAN -->|"Send('worker', task_0)"| W0["Worker #0\n(Isolated Input)"]
    PLAN -->|"Send('worker', task_1)"| W1["Worker #1\n(Isolated Input)"]
    PLAN -->|"Send('worker', task_2)"| W2["Worker #2\n(Isolated Input)"]
    W0 -->|"results: [r0]"| RED[("Pure Reducer\n(Sort by index)")]
    W1 -->|"results: [r1]"| RED
    W2 -->|"results: [r2]"| RED
    RED --> SYN["Fan-In Synthesizer"]
    SYN --> END((END))
```

### Static Parallel Specialists

```mermaid
flowchart LR
    START((START)) --> D["Dispatcher"]
    D --> SEC["Security Reviewer"]
    D --> PERF["Perf Reviewer"]
    D --> COST["Cost Reviewer"]
    SEC --> SYN["Aggregator"]
    PERF --> SYN
    COST --> SYN
    SYN --> END((END))
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Import | Role in Parallel Agents |
| :--- | :--- |
| `from langgraph.types import Send` | `Send(node="worker_name", arg={"task": ...})` spawns dynamic parallel tasks. |
| `builder.add_conditional_edges("planner", route_to_workers, ["worker", "synthesizer"])` | Returning `list[Send]` fans out; returning `"synthesizer"` handles the empty-list edge case cleanly. |
| `Annotated[list[T], merge_sorted]` | Pure reducer merging parallel outputs deterministically (prevents `InvalidUpdateError`). |
| `config={"max_concurrency": 4}` | Bounds simultaneous parallel workers to respect LLM API rate limits. |
| `builder.add_edge(["sec", "perf", "cost"], "aggregator")` | Explicit static fan-in waiting for all listed branches before running `aggregator`. |
| `from langchain.agents import create_agent` | Current (`>= 1.0.0`) factory for specialist worker agents inside parallel branches. |

---

## 8. Syntax & Code Explanations

### 8.1 Dynamic `Send()` Fan-Out with Empty-Input Guard

```python
from langgraph.types import Send

class WorkerInput(TypedDict):
    task_id: int
    task_text: str

def fan_out_tasks(state: MapReduceState) -> list[Send] | str:
    """Spawn one isolated worker per task, or skip straight to synthesizer if empty."""
    if not state["tasks"]:
        return "synthesizer"
    return [
        Send("worker", {"task_id": idx, "task_text": text})
        for idx, text in enumerate(state["tasks"])
    ]
```

### 8.2 Deterministic Order-Preserving Reducer

```python
def merge_by_task_id(
    existing: list[TaskResult],
    incoming: list[TaskResult],
) -> list[TaskResult]:
    """Pure, deterministic, deduplicating reducer sorted by task_id."""
    by_id = {r["task_id"]: r for r in existing}
    for item in incoming:
        by_id[item["task_id"]] = item
    return [by_id[k] for k in sorted(by_id)]
```

**Why this beats bare `operator.add`:**
If worker #2 finishes before worker #0 due to network jitter, `operator.add` can yield `[r2, r0, r1]` — making diffs and tests flaky. Sorting by `task_id` inside the pure reducer guarantees `[r0, r1, r2]` **every single run**.

---

## 9. Step-by-Step Implementation

1. **Confirm tasks are truly independent** — if Task B needs Task A's output, run them sequentially, not in parallel.
2. **Define separate `WorkerInput` and `MapReduceState` schemas** so each spawned worker sees only its own slice.
3. **Add a pure deterministic reducer** on every channel written by multiple branches (`merge_by_task_id` or `operator.add`).
4. **Return `list[Send]` (handling the empty list!)** from your conditional fan-out router.
5. **Isolate per-worker failures** — return `status="error"` records instead of letting one bad item crash all siblings.
6. **Cap concurrency** with `config={"max_concurrency": K}` in production to avoid 429 rate-limit storms.
7. **Aggregate cleanly** in a single `synthesizer` node distinguishing succeeded vs. failed items.

---

## 10. Practical Examples

See [code/01_parallel_agents.py](./code/01_parallel_agents.py) for a complete runnable offline demo combining:
- Dynamic `Send()` map-reduce over variable-length task lists.
- Pure `merge_by_task_id` reducer guaranteeing deterministic order even under reversed completion.
- Isolated `WorkerInput` payload + partial failure isolation (1 failed item does not drop the other 3).
- Empty-input short-circuit straight to `synthesizer`.

---

## 11. Expected Output

Running `python 10-multi-agent-systems/07-parallel-agents/code/01_parallel_agents.py` with `langgraph >= 1.0.0` installed produces output similar to the following *(illustrative — `langgraph` is not preinstalled in this audit environment)*:

```text
=== Parallel Agents (Send Map-Reduce) Demo (Offline) ===
Tasks dispatched: 4
Results (deterministically sorted by task_id):
- [0] ok    | latency: P95 reduced by 38% via caching
- [1] ok    | security: zero critical findings in auth diff
- [2] error | Simulated timeout on 'external_benchmark'
- [3] ok    | cost: estimated savings $1,200/month

Summary: 3/4 succeeded, 1 failed (partial synthesis preserved).
Empty-list run: 0/0 succeeded (skipped worker cleanly).

All assertions passed.
```

---

## 12. Real-World Applications

- **Document Map-Reduce Summarization:** Split a 100-page PDF into 20 chunks, summarize all chunks concurrently via `Send`, synthesize executive brief.
- **Multi-Lens Code Review:** Run Security, Performance, Style, and Test-Coverage agents in parallel on every pull request.
- **Parallel Search & Verification:** Fan out 5 sub-queries across web/docs/SQL simultaneously, deduplicate evidence, synthesize cited answer.
- **Best-of-N / Self-Consistency Voting:** Spawn 3 independent reasoning passes in parallel and let a judge node select the consensus answer.

---

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Cuts wall-clock latency to ~`max(t_i)` | Burst **token cost and API rate-limit pressure** (`max_concurrency` needed) |
| Clean scaling to dynamic batch sizes via `Send()` | Missing reducers cause immediate `InvalidUpdateError` crashes |
| Partial failure tolerance when workers return status dicts | Harder to coordinate shared mutable state (must stay independent!) |

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| **Writing to a non-reduced state key in parallel** | `InvalidUpdateError: Can receive only one value per step` | Annotate shared output keys with a pure reducer (`Annotated[list[T], ...]`). |
| **Assuming parallel branches finish in dispatch order** | Flaky ordering in final reports and tests | Include `task_id` and sort deterministically in reducer or synthesizer. |
| **Returning `[]` from a `Send` function expecting fan-in** | Graph ends abruptly without running `synthesizer` | Explicitly return `"synthesizer"` when the task list is empty. |
| **No `max_concurrency` limit on large batches** | HTTP 429 rate-limit cascade across all workers | Set `config={"max_concurrency": N}` and handle per-worker errors gracefully. |
| **Running dependent steps in parallel** | Stale/missing context causing hallucinated outputs | Keep strict data dependencies sequential across supersteps. |

---

## 15. Best Practices

1. **Minimize worker payloads** — pass only the item slice each worker needs inside `Send("worker", slice)`.
2. **Always sort or key merged results** for reproducible outputs.
3. **Treat partial failures as data** (`status="error"`, `error_msg`) rather than aborting the whole batch.
4. **Combine with `RetryPolicy`** on worker nodes for transient network/429 glitches.
5. **Throttle via `max_concurrency`** sized to your provider's RPM/TPM limits.

---

## 16. Comparison with Related Concepts

| Pattern | Parallelism | Worker Count | Best Use Case |
| :--- | :---: | :---: | :--- |
| **Static Fan-Out** | Yes (compile-time) | Fixed (e.g., 3 reviewers) | Security + Perf + Cost checks |
| **Dynamic `Send()` Map-Reduce** | Yes (runtime) | Variable (`N` items) | Chunk summarization, batch triage |
| **Supervisor Pattern** | Usually sequential (can combine with `Send`) | Dynamic routing | Dependent multi-step planning |
| **Sequential Pipeline** | No | Fixed | Steps where B strictly requires A |

---

## 17. Key Takeaways

- LangGraph executes nodes in the same superstep **concurrently** using **static fan-out** or **dynamic `Send()`**.
- Every key updated concurrently **must** have a **pure reducer** — sorting by `task_id` eliminates order flakiness.
- Guard empty batches, isolate per-item errors, and cap concurrency via `max_concurrency`.

---

## 18. Interview Questions & Answers

1. **Q: What causes `InvalidUpdateError: Can receive only one value per step` in a parallel LangGraph workflow?**  
   **A:** Two or more nodes running in the same superstep returned updates for a state key that has no reducer attached (it defaults to last-value overwrite, which is ambiguous for concurrent writes). Adding `Annotated[list[T], operator.add]` or a custom pure reducer resolves it cleanly.

2. **Q: When should you use `Send()` instead of static fan-out edges?**  
   **A:** Use static fan-out when you have a fixed, known set of distinct specialist nodes (e.g., Security, Performance, Cost). Use `Send()` when the number of parallel tasks — or the per-task payload — is only known at runtime (e.g., summarizing `N` retrieved documents).

3. **Q: How do you guarantee deterministic output ordering from parallel `Send()` workers?**  
   **A:** Attach a stable `task_id` (index or key) to every `Send()` payload, echo it back in the worker result, and merge via a pure reducer (or synthesizer step) that sorts deterministically by `task_id`.

4. **Q: How do you prevent one failing branch from killing an entire parallel fan-out of 10 workers?**  
   **A:** Catch expected errors inside the worker node and return a structured `{"task_id": i, "status": "error", "error": ...}` entry into the reducer. The fan-in synthesizer then produces a partial result noting which items succeeded and which need retry or human follow-up.

5. **Q: What happens if a `Send()` routing function returns an empty list `[]`?**  
   **A:** If nothing else is scheduled, execution terminates without invoking the fan-in node. Returning `"synthesizer"` explicitly when `tasks` is empty ensures downstream finalization and consistent output schemas.

---

## 19. Official Documentation & References

- [LangGraph Graph API (`Send` & Map-Reduce)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Workflows & Agents (Parallelization)](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

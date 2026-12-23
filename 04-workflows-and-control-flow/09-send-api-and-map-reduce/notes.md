# Notes — Send API and Map-Reduce

> Module: **04 — Workflows & Control Flow** | Subtopic: **09 — Send API and Map-Reduce**

---

## 1. Introduction

Suppose a user uploads 3 PDFs today and 40 PDFs tomorrow—or an orchestrator plans 2 subtasks for one prompt and 7 subtasks for another. You **cannot** draw 40 static edges at compile time because you don't know how many workers you need until the graph is actually running.

LangGraph's **`Send` API** unlocks **dynamic map-reduce**: a single node definition (e.g., `analyze_document`) is instantiated *N* times in parallel at runtime, each with its own isolated payload, and all *N* outputs fold cleanly back into the parent graph's state via a reducer.

---

## 2. What Is the Concept?

`Send` (from `langgraph.types`) takes two arguments:

```python
from langgraph.types import Send

Send("analyze_document", {"doc_id": doc["id"], "text": doc["text"]})
```

- **First argument (`node`):** Name of the target worker node registered in the graph.
- **Second argument (`arg`):** The custom **private state payload** handed to that specific worker instance (completely independent from the parent graph's full state!).

When a conditional edge returns a `list[Send]`:
1. LangGraph executes all *N* worker instances in the **same superstep** (*Map* phase).
2. Each worker returns a partial dict targeting a reducer-backed key in the **parent** state (e.g., `{"worker_results": [item_result]}`).
3. LangGraph folds all *N* outputs together via the reducer and invokes the downstream node (`reduce_results`, the *Reduce* phase) once all workers finish!

---

## 3. Why It Is Important

- **Handles unknown runtime fan-out:** Works identically whether there is 1 item, 5 items, or 100 items.
- **Massive latency savings:** Maps *N* independent LLM/API calls concurrently inside one superstep instead of looping sequentially *N* times.
- **Clean context isolation:** Each worker receives *only* its assigned document/subtask—no token bloat or accidental cross-contamination between sibling items.
- **Foundation of Orchestrator-Worker:** Virtually every deep-research, batch-summarization, and multi-file code-review system in LangGraph is powered by `Send`.

---

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **`Send(node, arg)`** | Dynamic edge instruction spawning one invocation of `node` with private input `arg`. |
| **Map Phase** | Parallel execution of all *N* worker instances spawned by `Send`. |
| **Reduce Phase** | Downstream aggregation node combining the reducer-accumulated worker outputs into a final result. |
| **Parent State (`OverallState`)** | Graph schema holding the input batch, reducer-backed `worker_results`, and final reduced output. |
| **Worker State (`WorkerState`)** | Narrow private schema representing a single item handed to `Send(worker, item_state)`. |
| **Empty Fan-Out Guard** | Handling `items == []` explicitly by routing directly to `reduce_results` instead of returning `[]` (which would stop early!). |
| **Partial-Failure Isolation** | Catching per-item exceptions inside the worker so 1 bad document doesn't kill the other 19. |

---

## 5. How It Works Internally

Suppose `split_and_dispatch` runs on a batch of 3 documents `[D1, D2, D3]`:

1. **Superstep 1 (`prepare_batch`):** Validates/chunks documents and saves `items = [D1, D2, D3]` in `OverallState`.
2. **Conditional Edge (`fan_out_workers`):** Returns:
   ```python
   [
       Send("map_document", {"doc_id": "D1", "text": "..."}),
       Send("map_document", {"doc_id": "D2", "text": "..."}),
       Send("map_document", {"doc_id": "D3", "text": "..."}),
   ]
   ```
3. **Superstep 2 (Map — 3 parallel instances of `map_document`):**
   - Instance 1 sees only `D1` → returns `{"mapped_results": [{"doc_id": "D1", ...}]}`.
   - Instance 2 sees only `D2` → returns `{"mapped_results": [{"doc_id": "D2", ...}]}`.
   - Instance 3 sees only `D3` → returns `{"mapped_results": [{"doc_id": "D3", ...}]}`.
4. **Barrier Merge (End of Superstep 2):** `mapped_results` uses `Annotated[list[dict], operator.add]`, so LangGraph merges all 3 single-item lists into a 3-element list on `OverallState` (zero `InvalidUpdateError`!).
5. **Superstep 3 (`reduce_results`):** Sorts `mapped_results` deterministically by `doc_id`, computes totals/rankings/summary, and routes to `END`.

**Critical Edge Case — What if `items` is empty (`[]`)?**
If `fan_out_workers` returns an empty list `[]`, LangGraph schedules **zero** next nodes and stops right after `prepare_batch`—`reduce_results` never runs! Always guard against `not items` by returning `"reduce_results"` (or `Send("reduce_results", ...)` / routing to the reducer directly).

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    S(["START"]) --> P["prepare_batch"]
    P -->|"items non-empty:<br/>Send(d1)"| W1["map_document #1"]
    P -->|"Send(d2)"| W2["map_document #2"]
    P -->|"Send(dN)"| WN["map_document #N"]
    P -->|"items == []:<br/>skip map"| RED["reduce_results<br/>(reducer join)"]
    W1 & W2 & WN -->|"operator.add"| RED
    RED --> E(["END"])
```

---

## 7. Important APIs, Classes, Methods & Parameters

### `Send` in Conditional Edge
```python
from langgraph.types import Send

def fan_out_workers(state: OverallState) -> list[Send] | str:
    if not state["documents"]:
        return "reduce_results"  # Guard: never drop an empty batch silently!
    return [
        Send("map_document", {"doc_id": doc["id"], "text": doc["text"]})
        for doc in state["documents"]
    ]

builder.add_conditional_edges(
    "prepare_batch",
    fan_out_workers,
    ["map_document", "reduce_results"],
)
```

### `Send` Inside `Command` (Alternative v1.0 Pattern)
You can also emit `Send` objects directly from a planner node without a separate conditional edge:
```python
from langgraph.types import Command, Send

def plan_and_dispatch(state: OverallState) -> Command[Literal["map_document", "reduce_results"]]:
    if not state["documents"]:
        return Command(update={"summary": "No documents"}, goto="reduce_results")
    return Command(
        update={"total_dispatched": len(state["documents"])},
        goto=[Send("map_document", doc) for doc in state["documents"]],
    )
```

---

## 8. Syntax & Code Explanations

### Narrow Worker State vs Overall State
```python
class OverallState(TypedDict):
    documents: list[DocumentItem]
    mapped_results: Annotated[list[MappedDocResult], operator.add]
    final_report: str
    total_words: int

class WorkerState(TypedDict):
    doc_id: str
    text: str
```
Notice the key magic:
- `map_document(state: WorkerState)` receives **only** `doc_id` and `text`!
- `map_document` returns `{"mapped_results": [...]}`—a key that lives on `OverallState` with an `operator.add` reducer!
- Each worker wraps its output in a **single-element list** `[result]` so `operator.add` concatenates all worker outputs cleanly.

### Always Sort Results in the Reducer / Synthesizer
Because parallel workers finish in arbitrary wall-clock order, always sort inside `reduce_results`:
```python
ordered = sorted(state["mapped_results"], key=lambda r: r["doc_id"])
```
This guarantees reproducible reports, stable prompts, and rock-solid unit tests.

---

## 9. Step-by-Step Implementation

1. **Define `OverallState`** with input items, a reducer-backed collector (`mapped_results: Annotated[list[...], operator.add]`), and final aggregated fields.
2. **Define narrow `WorkerState`** containing only the fields one worker needs.
3. **Write the planner/prep node** to validate/chunk inputs.
4. **Write the worker node** taking `WorkerState` and returning `{"mapped_results": [single_result]}` (catching per-item errors cleanly if partial success is desired).
5. **Write the fan-out function** returning `[Send("worker", item) for item in items]`, with an explicit fallback `"reduce_results"` when `items` is empty.
6. **Wire `worker -> reduce_results -> END`** and sort results deterministically inside `reduce_results`.
7. **Test 3 batch sizes:** empty (`0`), single (`1`), and multi-item (`4+`) batches including one malformed/error item.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

See the full runnable offline example in [code/01_send_api_and_map_reduce.py](./code/01_send_api_and_map_reduce.py). It maps a variable-length batch of documents to independent `map_document` workers via `Send` (with private `WorkerState` and per-item validation), merges results with `operator.add`, sorts deterministically in `reduce_results`, and gracefully handles an empty `[]` batch.

---

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in the audit environment; run `python code/01_send_api_and_map_reduce.py` with `langgraph>=1.0.0` to observe live output).

```text
=== Dynamic Map-Reduce (Send API) Results ===
  [batch_4] total_docs=4 ok=3 errors=1 total_words=19 | ids=['D1', 'D2', 'D3', 'D4']
  [batch_1] total_docs=1 ok=1 errors=0 total_words=4  | ids=['ONLY']
  [empty_0] total_docs=0 ok=0 errors=0 total_words=0  | report='No documents to process.'

All assertions passed.
```

---

## 12. Real-World Applications

- **Batch document summarization:** Upload *N* PDFs/emails, summarize each in parallel, synthesize one executive brief.
- **Deep research (Orchestrator-Worker):** Planner generates *K* targeted web/doc queries, fans out *K* research workers via `Send`, writes one cited report.
- **Multi-file code review / migration:** Run a reviewer worker per changed PR file simultaneously and assemble a unified review.
- **E-commerce / catalog enrichment:** Process variable-length SKU lists concurrently with isolated error reporting per SKU.
- **Map-reduce QA over long books:** Chunk a 500-page document into chapters, extract relevant evidence per chapter in parallel, merge final answer.

---

## 13. Advantages & Limitations

### Advantages
- **True runtime parallelism** for arbitrary batch sizes.
- **Context isolation:** Each worker sees only its own item—lower token cost and zero sibling interference.
- **Fault isolation:** Wrapping worker logic lets bad items return error records while good items succeed.
- **Seamless integration with reducers & checkpointing.**

### Limitations
- **Unbounded concurrency risk:** Sending 5,000 items simultaneously can trigger API rate limits (429s) or memory spikes—cap/batch items via `max_concurrency` in `RunnableConfig` or chunking!
- **Empty list trap:** Returning `[]` silently terminates the branch without running the reducer unless guarded.
- **Non-deterministic completion order:** Always sort/key-index inside the reducer before rendering final output.
- **No direct worker-to-worker communication:** Sibling workers cannot see each other's findings until the reduce step.

---

## 14. Common Mistakes & Troubleshooting

1. **Returning a bare dict instead of a 1-item list into `Annotated[list[...], operator.add]`:**
   - `return {"mapped_results": single_dict}` raises a `TypeError` during `operator.add`! Always return `{"mapped_results": [single_dict]}`.
2. **Returning `[]` on empty input lists:**
   - Execution halts silently before `reduce_results`. Always check `if not items: return "reduce_results"`.
3. **Writing a non-reducer key from workers:**
   - Every worker executes in the **same superstep**! Returning `{"last_doc": ...}` on a plain `str` key raises `InvalidUpdateError`.
4. **Assuming worker output order matches input order:**
   - Sort `state["mapped_results"]` by `doc_id` or original index inside `reduce_results`.
5. **Passing the entire parent state into every worker:**
   - Defeats the isolation benefit and inflates prompt tokens/checkpoint size. Pass only the minimal `WorkerState` fields needed.

---

## 15. Best Practices

- **Define a minimal private `WorkerState` TypedDict** for every `Send` target.
- **Include an explicit empty-batch guard** routing directly to the reduce node.
- **Wrap item processing in error handling** so one bad record becomes `{"status": "error", ...}` instead of aborting the whole map phase.
- **Cap concurrency in production** using `config={"max_concurrency": 10}` (and/or chunking large batches) to respect LLM/API rate limits.
- **Sort reduced results deterministically** by ID or input index.

---

## 16. Comparison with Related Concepts

| Mechanism | Worker Count | Same Node Reused? | Private Payload per Branch? | Best Used When |
| :--- | :--- | :---: | :---: | :--- |
| **Static Fan-Out (`add_edge`)** | Fixed at compile time | No (distinct nodes) | No (shared state snapshot) | Fixed set of distinct checks |
| **Conditional Multi-Fan-Out** | Subset of fixed nodes | No | No (shared state snapshot) | Optional checks among known nodes |
| **`Send` Map-Reduce** | **Dynamic at runtime** | **Yes (*N* copies)** | **Yes (`WorkerState`)** | Variable-length lists, Orchestrator-Worker |
| **Loops & Cycles** | Sequential 1 at a time | Yes (iteratively) | No | Dependent iterative refinement |

---

## 17. Key Takeaways

- `Send(node, payload)` dynamically spawns parallel workers in the same superstep using isolated private payloads.
- Always collect worker outputs via a reducer (`Annotated[list[...], operator.add]`), returning **single-item lists** from each worker.
- Guard against empty input lists (`items == []`) so `reduce_results` still runs.
- Sort worker results inside `reduce_results` for deterministic outputs.
- Respect downstream rate limits with `max_concurrency` when fanning out large batches.

---

## 18. Interview Questions & Answers

**Q1. Why can't static `add_edge` fan-out replace `Send`?**  
Static edges require every branch node to be known and wired at compile time. `Send` lets you decide *at runtime* both how many workers to spawn (0, 1, 5, or 100) and what unique private payload each worker receives.

**Q2. What happens if a `Send` fan-out function returns an empty list `[]`?**  
LangGraph schedules zero successor nodes and stops execution immediately after the source node—meaning the `reduce_results` node never executes. Always guard against empty inputs by returning the reduce node's name directly.

**Q3. Can a `Send` worker have a completely different `TypedDict` input schema from the parent graph?**  
Yes—that is actually best practice. The worker receives only the `arg` dictionary passed into `Send(node_name, arg)`, while its returned partial dict writes into reducer-backed keys defined on the parent graph's state.

**Q4. Why must a `Send` worker return `{"results": [item]}` instead of `{"results": item}` when `results` uses `operator.add`?**  
Because `operator.add` performs list concatenation (`existing_list + update`). Returning a bare dict or string causes a `TypeError` (or unexpected character/key concatenation) when LangGraph merges the superstep updates.

**Q5. How do you control rate limits when `Send` spawns 200 LLM workers at once?**  
Pass `max_concurrency` in `RunnableConfig` (e.g., `graph.invoke(state, config={"max_concurrency": 10})`) and/or batch items into bounded chunks before dispatching `Send`.

**Q6. What is the difference between returning `list[Send]` from `add_conditional_edges` versus `Command(goto=[Send(...)])`?**  
Both schedule identical dynamic parallel workers. Use `add_conditional_edges` when you want the planner/dispatcher kept separate from routing; use `Command(goto=[Send(...)])` when the planner node wants to update parent state (e.g., saving `plan` or `total_tasks`) and dispatch workers atomically in one step.

---

## 19. Official Documentation & References

- [Use the Graph API (`Send` & Map-Reduce)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide — Orchestrator-Worker](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

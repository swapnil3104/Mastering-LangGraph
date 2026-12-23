# Notes — 02: Building Graphs

> **Module:** 03 — Graph Construction · **LangGraph Target:** `>=1.0.0`
>
> Learn how to compose deterministic linear chains (`add_edge`, `add_sequence`) and parallel diamond fan-out/fan-in topologies with barrier joins and reducer-safe concurrent state updates.

---

## 1. Introduction

Real AI workflows are rarely a single straight line. Sometimes you need a crisp sequential pipeline (`extract → normalize → summarize`). Other times you want independent tasks to execute simultaneously (`count_chars` and `count_words` running in parallel) and then merge cleanly into a single report step.

In LangGraph, **graph topology** directly drives concurrency and synchronization. Because the runtime executes on a Pregel-inspired super-step loop, adding two outgoing edges from the same node *automatically* creates parallel fan-out—and passing a list of sources to `add_edge([...], target)` creates a deterministic barrier join.

---

## 2. What is the Concept?

- **Linear Topology (Chain):** Nodes run strictly one after another: `START → A → B → C → END`. Each step consumes the state produced by the previous step.
- **Fan-Out (Parallel Split):** A single node has multiple outgoing normal edges (`prepare → branch_a` and `prepare → branch_b`). Both downstream nodes are scheduled in the **same super-step** and execute concurrently.
- **Fan-In (Barrier Join):** A downstream node waits for **all** specified upstream branches to complete before running once: `add_edge(["branch_a", "branch_b"], "merge")`.
- **Diamond Topology:** The classic combination of fan-out followed by fan-in: `START → prepare → (branch_a | branch_b) → merge → END`.

---

## 3. Why It Is Important

- **Lower Latency:** Independent analyses, tool lookups, or LLM calls run concurrently in one super-step instead of sequentially summing their latencies.
- **Predictable Synchronization:** Barrier edges prevent join nodes from firing prematurely with half-complete data when branches have different step depths.
- **Safe Concurrent State Merging:** Understanding reducers avoids `InvalidUpdateError` crashes the moment two parallel nodes touch the same state key.
- **Readable Architecture:** Choosing `add_sequence()` for boring linear stretches keeps visual emphasis on the branching and parallel parts that actually matter.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Pregel Super-Step** | A discrete execution tick in LangGraph's runtime. All nodes scheduled for the current tick execute concurrently; their returned updates are merged atomically before the next tick begins. |
| **BSP (Bulk Synchronous Parallel)** | The execution model underlying Pregel: *compute → barrier synchronize → apply reducers → trigger next super-step*. |
| **Fan-Out** | One node activating multiple successor nodes simultaneously via multiple `add_edge(source, target)` calls (or conditional/dynamic `Send`). |
| **Barrier Fan-In (Waiting Edge)** | `add_edge(["a", "b"], "join")`, which holds `"join"` until **both** `"a"` and `"b"` have completed. |
| **Naive Fan-In** | Calling `add_edge("a", "join")` and `add_edge("b", "join")` separately; if `"a"` and `"b"` finish in *different* super-steps, `"join"` executes **twice**. |
| **Reducer** | A binary merge function attached via `Annotated[T, reducer_fn]` (such as `operator.add`) that safely combines concurrent writes to the same key. |
| **`add_sequence()`** | Convenience method on `StateGraph` that registers a list of nodes and connects them linearly in order. |
| **`defer=True`** | Node flag on `add_node` that defers execution until all other active pending tasks in the graph have completed. |

---

## 5. How It Works Internally

Let's trace the diamond graph in [01_linear_and_diamond_graph.py](./code/01_linear_and_diamond_graph.py) super-step by super-step:

1. **Super-Step 1 (`prepare`):**
   - Triggered by `START → prepare`.
   - Reads `"  Build clean diamond graphs  "`, returns `{"text": "Build clean diamond graphs"}`.
   - Channel `text` (`LastValue`) updates atomically.
2. **Super-Step 2 (`count_chars` + `count_words` in parallel):**
   - Both outgoing edges from `prepare` fire together.
   - Both nodes read the **exact same immutable snapshot** of state from the end of Super-Step 1.
   - `count_chars` returns `{"metrics": ["chars=26"]}`.
   - `count_words` returns `{"metrics": ["words=4"]}`.
   - At the end of Super-Step 2, LangGraph applies the `operator.add` reducer on `metrics`, producing `["chars=26", "words=4"]` (or `["words=4", "chars=26"]`—wait: LangGraph preserves deterministic edge/node ordering for updates within a super-step, though sorting during aggregation is still best practice for external safety).
   - **What if `metrics` had no reducer?** LangGraph would raise `InvalidUpdateError: At key 'metrics': Can receive only one value per step.`
3. **Super-Step 3 (`assemble_report`):**
   - The barrier edge `["count_chars", "count_words"] → assemble_report` is now fully satisfied.
   - Reads `state["metrics"]`, sorts entries deterministically, and returns `{"report": "Report -> chars=26, words=4"}`.
4. **Termination:**
   - Edge `assemble_report → END` completes the run.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START((START)) --> PREP["prepare\n(Super-Step 1)"]
    PREP --> CHARS["count_chars\n(Super-Step 2 — Parallel)"]
    PREP --> WORDS["count_words\n(Super-Step 2 — Parallel)"]
    CHARS --> JOIN["assemble_report\n(Super-Step 3 — Barrier Join)"]
    WORDS --> JOIN
    JOIN --> END((END))

    classDef step1 fill:#eef2ff,stroke:#4f46e5,stroke-width:1.5px,color:#1e1b4b
    classDef step2 fill:#ecfdf5,stroke:#059669,stroke-width:2px,color:#064e3b
    classDef step3 fill:#fff7ed,stroke:#ea580c,stroke-width:2px,color:#7c2d12
    class PREP step1
    class CHARS,WORDS step2
    class JOIN step3
```

---

## 7. Important APIs, Classes, Methods & Parameters

### `StateGraph.add_edge(start_key, end_key)`
- **Single source:** `builder.add_edge("prepare", "count_chars")` — activates `"count_chars"` in the super-step after `"prepare"`.
- **Multiple outgoing calls (fan-out):** Calling `add_edge("prepare", "a")` and `add_edge("prepare", "b")` schedules both `"a"` and `"b"` concurrently.
- **List source (barrier fan-in / waiting edge):** `builder.add_edge(["count_chars", "count_words"], "assemble_report")` — waits for **all** nodes in the list before scheduling `"assemble_report"` once.

### `StateGraph.add_sequence(nodes)`
```python
builder.add_sequence([step_one, step_two, step_three])
builder.add_edge(START, "step_one")
builder.add_edge("step_three", END)
```
- Accepts a sequence of callables (named by `__name__`) or `(name, callable)` tuples.
- Registers every node **and** chains consecutive edges (`step_one → step_two → step_three`) automatically.
- You still attach `START` to the first node and the last node to `END` (or to parallel fan-out edges).

### `Annotated[T, reducer]`
- Built-in example: `metrics: Annotated[list[str], operator.add]`
- Custom dict reducer example:
  ```python
  def merge_dicts(left: dict[str, int], right: dict[str, int]) -> dict[str, int]:
      return {**left, **right}
  ```

### `add_node(..., defer=True)`
- Useful when joining dynamic or conditional branches where not every branch is guaranteed to run on every execution. A deferred node runs once *after* all other active tasks finish.

---

## 8. Syntax & Code Explanations

Key snippet from [01_linear_and_diamond_graph.py](./code/01_linear_and_diamond_graph.py):

```python
class AnalysisState(TypedDict):
    text: str
    metrics: Annotated[list[str], operator.add]
    report: str

# Fan-out: both outgoing edges activate together in Super-Step 2.
builder.add_edge("prepare", "count_chars")
builder.add_edge("prepare", "count_words")

# Barrier fan-in: waits until BOTH count_chars and count_words complete.
builder.add_edge(["count_chars", "count_words"], "assemble_report")
```

- **Why `sorted(state["metrics"])` in `assemble_report`?** Making aggregation independent of arrival order guarantees reproducible reports, cleaner tests, and predictable prompt inputs when passed to an LLM.
- **Why only return `{"metrics": [f"chars={len(...)}"]}` (single-element list)?** Because `operator.add` concatenates lists! Returning `state["metrics"] + [new_item]` would duplicate every previous item already in `state["metrics"]`.

---

## 9. Step-by-Step Implementation

1. **Identify independent vs. dependent stages:** Put dependent steps in a linear chain (`add_sequence` or `add_edge`); put independent steps in parallel fan-out branches.
2. **Audit shared keys:** List every state key written by more than one parallel node and attach an associative reducer (e.g., `operator.add` or a pure dict-merge reducer)—or give each branch its own dedicated output key.
3. **Wire the fan-out:** Connect the split node to each parallel branch.
4. **Wire the barrier join:** Use `add_edge(["branch_1", "branch_2", ...], "join_node")` instead of separate single-source edges.
5. **Aggregate deterministically:** Sort lists or key dictionaries inside the join node.
6. **Inspect the topology:** Print `app.get_graph().draw_mermaid()` to verify there are no missing barrier edges or accidental serial chains.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

### Example A — Diamond Fan-Out / Fan-In (from repo code)

See [01_linear_and_diamond_graph.py](./code/01_linear_and_diamond_graph.py).

### Example B — Hybrid `add_sequence()` + Parallel Branches with Disjoint Keys

```python
from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class DocState(TypedDict):
    raw: str
    clean: str
    char_count: int
    word_count: int
    summary: str


def strip_text(state: DocState) -> dict[str, str]:
    return {"clean": state["raw"].strip()}


def lower_text(state: DocState) -> dict[str, str]:
    return {"clean": state["clean"].lower()}


def count_chars(state: DocState) -> dict[str, int]:
    return {"char_count": len(state["clean"])}


def count_words(state: DocState) -> dict[str, int]:
    return {"word_count": len(state["clean"].split())}


def summarize(state: DocState) -> dict[str, str]:
    return {
        "summary": f"{state['word_count']} words, {state['char_count']} chars"
    }


builder = StateGraph(DocState)
builder.add_sequence([strip_text, lower_text])
builder.add_node("count_chars", count_chars)
builder.add_node("count_words", count_words)
builder.add_node("summarize", summarize)

builder.add_edge(START, "strip_text")
builder.add_edge("lower_text", "count_chars")
builder.add_edge("lower_text", "count_words")
builder.add_edge(["count_chars", "count_words"], "summarize")
builder.add_edge("summarize", END)

app = builder.compile()
```

Notice that because `count_chars` writes only `char_count` and `count_words` writes only `word_count`, no reducer is needed on those disjoint keys!

---

## 11. Expected Output

> **Note:** Outputs below are **illustrative** because `langgraph` is not preinstalled in this static audit environment. Run locally with `langgraph>=1.0.0` to verify.

Running `python 03-graph-construction/02-building-graphs/code/01_linear_and_diamond_graph.py`:

```text
Report -> chars=26, words=4
```

(The stripped text `"Build clean diamond graphs"` contains 26 characters and 4 words.)

For Example B invoked with `{"raw": "  Hello LangGraph  "}`:

```text
{'raw': '  Hello LangGraph  ', 'clean': 'hello langgraph', 'char_count': 15, 'word_count': 2, 'summary': '2 words, 15 chars'}
```

---

## 12. Real-World Applications

- **Parallel RAG Retrieval:** Fan out simultaneously to vector search, BM25 keyword search, and SQL metadata lookup; merge and rerank in a barrier join.
- **Multi-Angle Content Review:** Run tone check, PII scan, and citation verification in parallel on the same draft before publishing.
- **Multi-LLM Ensemble / Judge Patterns:** Query multiple models in parallel on the same prompt and synthesize or score outputs in an aggregator node.
- **ETL & Data Enrichment:** Linear normalization sequence followed by parallel enrichment calls (geolocation, sentiment, entity extraction).

---

## 13. Advantages & Limitations

**Advantages**
- Built-in concurrency without manually writing `asyncio.gather()` or `ThreadPoolExecutor` boilerplate.
- Atomic super-step state commits eliminate race conditions on shared state reads.
- `add_edge([...], target)` provides clean, declarative barrier synchronization.

**Limitations**
- Every parallel branch in a standard diamond graph runs **even if you only need dynamic N branches** (use `Send` from `langgraph.types` in Module 04 for dynamic map-reduce fan-out).
- The slowest branch inside a super-step dictates the latency before the barrier join fires (straggler effect).
- If a parallel branch raises an unhandled exception, the super-step fails unless handled with a `RetryPolicy` or node-level fallback.

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom / Error | Fix |
| :--- | :--- | :--- |
| Writing the same non-reducer key from 2 parallel nodes | `InvalidUpdateError: Can receive only one value per step` | Attach a reducer (`Annotated[list[str], operator.add]`) or write to separate keys. |
| Returning `state["metrics"] + [x]` with an `operator.add` reducer | Exponentially duplicated list items | Return only the **new delta**: `{"metrics": [x]}`. |
| Separate edges into join node with asymmetric branch lengths | Join node runs **twice** (once per arriving super-step) | Use a single waiting edge: `add_edge(["left_end", "right_end"], "join")`. |
| Using `add_sequence([a, b])` and forgetting `START` / `END` | `Graph must have an entrypoint` error on compile | Explicitly add `add_edge(START, "a")` and `add_edge("b", END)`. |
| Non-deterministic report formatting | Flaky snapshot tests when branches finish in varied order | Sort or key merged results inside the aggregator node. |

---

## 15. Best Practices

1. **Prefer disjoint keys when possible:** If branch A produces `sentiment` and branch B produces `keywords`, give them separate keys—simpler than a reducer.
2. **Use associative, pure reducers when keys are shared:** Never mutate `left` inside a custom reducer function; return a new list/dict.
3. **Always use barrier syntax `add_edge([...], join)`** for fan-in convergence—even if branches currently have equal depth—so future refactoring cannot accidentally trigger double execution.
4. **Use `add_sequence()`** for multi-step linear segments to reduce boilerplate.
5. **Pair `add_node(..., defer=True)`** with conditional fan-out when only a subset of branches may execute dynamically.

---

## 16. Comparison with Related Concepts

| Pattern | Topology | When to Use |
| :--- | :--- | :--- |
| **Linear Chain (`add_edge` / `add_sequence`)** | `A → B → C` | Step B depends directly on Step A's output. |
| **Static Diamond Fan-Out/Fan-In** | `A → (B \| C) → D` | Fixed, known set of independent parallel tasks. |
| **Dynamic Fan-Out (`Send`)** | `A → [B(x_1), ..., B(x_n)] → D` | Number of parallel tasks is only known at runtime (e.g., per document chunk). |
| **Conditional Branching (`add_conditional_edges`)** | `A → (B OR C)` | Mutually exclusive routing (only one branch runs). |

---

## 17. Key Takeaways

- Multiple outgoing `add_edge` calls from one node create **parallel fan-out** within a single Pregel super-step.
- Passing a **list of source nodes** (`add_edge(["a", "b"], "join")`) creates a **barrier join** that runs `"join"` once after all listed branches finish.
- Any state key written by multiple parallel nodes **must** have a reducer (e.g., `Annotated[list[str], operator.add]`), and nodes must return **deltas only**.
- `add_sequence()` streamlines long linear chains without obscuring parallel structure.
- Always sort or key aggregated outputs inside fan-in nodes for deterministic behavior.

---

## 18. Interview Questions & Answers

**Q1. What happens in LangGraph if two parallel nodes both write to a `TypedDict` field declared as `summary: str` without a reducer?**
> LangGraph raises `InvalidUpdateError` at the end of the super-step because a default `LastValue` channel can accept at most one write per super-step. To fix it, either give each branch a separate key (`summary_a`, `summary_b`) or attach a reducer via `Annotated[...]`.

**Q2. What is the difference between calling `add_edge("a", "join"); add_edge("b", "join")` vs. `add_edge(["a", "b"], "join")`?**
> Calling them separately triggers `"join"` whenever *either* upstream node completes—if branch A is 1 step deep and branch B is 2 steps deep, `"join"` executes twice. The list-source syntax `add_edge(["a", "b"], "join")` is a barrier (waiting) edge that waits until *both* A and B finish and executes `"join"` once.

**Q3. If node `count_chars` and node `count_words` run in parallel, can `count_words` see the `metrics` update written by `count_chars`?**
> No. Under the Bulk Synchronous Parallel (BSP) model, every node in a super-step reads the same immutable state snapshot captured at the end of the previous super-step. Updates are applied via reducers only after the entire super-step completes.

**Q4. Why should a node writing to an `Annotated[list[str], operator.add]` key return `{"metrics": [new_val]}` instead of `{"metrics": state["metrics"] + [new_val]}`?**
> Because `operator.add` concatenates the returned list onto the existing channel list. Returning `state["metrics"] + [new_val]` appends the entire history again on every step, causing exponential duplicate entries.

**Q5. When would you choose `defer=True` on a join node instead of a static barrier edge?**
> Static barrier edges (`add_edge(["a", "b"], "join")`) work great when both `"a"` and `"b"` always execute. When conditional routing or dynamic `Send` branches mean *only some* branches run—or branches have variable depths—`defer=True` tells LangGraph to hold the join node until all other pending tasks in the run have settled.

**Q6. What convenience method replaces repetitive linear `add_edge` boilerplate?**
> `builder.add_sequence([fn1, fn2, fn3])` registers each callable (or `(name, callable)` tuple) and adds sequential edges between consecutive elements. You only need to wire `START` to the first node and the last node to `END` (or downstream fan-out branches).

---

## 19. Official Documentation & References

- [Graph API Overview — Edges](https://docs.langchain.com/oss/python/langgraph/graph-api#edges)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

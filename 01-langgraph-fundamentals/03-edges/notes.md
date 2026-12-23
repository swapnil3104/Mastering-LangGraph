# Notes — Edges

## 1. Introduction

Nodes define *what* happens; **edges** define *when* and *in what order* it happens. In LangGraph, edges aren't just pretty arrows in a diagram—they compile directly into Pregel synchronization primitives that control sequential handoffs, parallel execution, and barrier joins.

## 2. What is the Concept

An **edge** is a directed transition specifying the next node(s) scheduled after one or more upstream nodes finish a super-step.

LangGraph supports four core edge patterns:

1. **Normal (Static) Edge:** `builder.add_edge("a", "b")` — unconditionally schedules `"b"` after `"a"`.
2. **Fan-Out Edge:** Multiple outgoing edges from the same source (`add_edge("plan", "b")` and `add_edge("plan", "c")`) — schedules `"b"` and `"c"` **concurrently** in the next super-step.
3. **Fan-In (Waiting) Edge:** `builder.add_edge(["b", "c"], "merge")` — waits until **all** listed upstream nodes finish before running `"merge"` once.
4. **Conditional Edge:** `builder.add_conditional_edges(source, path, path_map)` — invokes a routing function at runtime to choose the next node(s) dynamically (previewed here, covered deeply in Module `04`).

## 3. Why It Is Important

- **Built-in concurrency:** Express parallel tool calls, multi-source retrieval, or parallel evaluations declaratively without writing `asyncio.gather()` boilerplate.
- **Safe synchronization:** Fan-in edges prevent a merge node from firing prematurely or firing multiple times with half-complete results.
- **Predictable data flow:** Combining fan-out edges with state reducers guarantees deterministic merging of concurrent updates.
- **Static analyzability:** Normal, fan-out, and fan-in edges appear accurately in `draw_mermaid()` without executing any code.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Static / Normal Edge** | Deterministic transition `add_edge("a", "b")` that always follows the same path. |
| **Fan-Out** | One node triggering two or more downstream nodes to run in parallel in the same super-step. |
| **Fan-In (Barrier Join)** | List-source edge `add_edge(["b", "c"], "merge")` requiring all listed upstream nodes to complete before firing `"merge"`. |
| **Concurrent Write Conflict** | Two nodes in the same super-step returning updates for the same unannotated `LastValue` key (`InvalidUpdateError`). |
| **Reducer** | `Annotated[T, reducer_fn]` merge rule allowing multiple writes to the same key within one super-step. |
| **Unreachable Node** | A registered node with no incoming path from `START`. |
| **Dead-End Node** | A node with no outgoing edge to another node or `END` (causes that branch to stop silently). |
| **Conditional Edge** | Dynamic runtime routing via `add_conditional_edges()` or `Command(goto=...)`. |
| **`Send`** | API from `langgraph.types` for dynamic map-reduce fan-out when the number of branches is known only at runtime. |

## 5. How It Works Internally

During `builder.compile()`, LangGraph converts edge declarations into internal Pregel **control channels**:

### Single Static Edge (`A -> B`)
- Creates an `EphemeralValue` trigger channel named `branch:to:B`.
- When `A` completes, it writes a marker into `branch:to:B`.
- In the **Plan** phase of the next super-step, Pregel sees `branch:to:B` updated and schedules `B`.

### Fan-Out (`plan -> search_docs`, `plan -> search_code`)
- When `plan` finishes, it writes to **both** `branch:to:search_docs` and `branch:to:search_code`.
- In the next super-step's **Plan** phase, Pregel schedules *both* nodes together.
- In the **Execute** phase, both nodes run concurrently against the *exact same frozen state snapshot* (neither sees the other's writes yet).

### Separate Incoming Edges vs. List Fan-In Edge (Crucial Distinction!)
- **Two separate edges** (`add_edge("b", "merge")` and `add_edge("c", "merge")`):
  - If `b` and `c` finish in the *same* super-step, `merge` runs once.
  - If `b` takes 1 step and `c` takes 2 steps (`c -> c2 -> merge`), `merge` fires **twice** (once when `b` finishes, again when `c2` finishes)!
- **List fan-in edge** (`add_edge(["b", "c"], "merge")`):
  - Compiles to a **`NamedBarrierValue`** channel containing the set `{"b", "c"}`.
  - Pregel records each upstream node as it completes, and triggers `merge` **exactly once** when *all* members of the barrier set have arrived—even if branches have unequal lengths!

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    START(("START")) --> plan["plan<br/>(Step 1)"]

    plan --> docs["search_docs<br/>(Step 2 - parallel)"]
    plan --> code["search_code<br/>(Step 2 - parallel)"]

    docs --> merge["merge<br/>(Step 3 - barrier join)"]
    code --> merge

    merge --> END(("END"))
```

**Super-step trace of `02_multiple_edges.py`:**

| Super-Step | Active Node(s) | Snapshot `results` Seen | Writes Emitted | Next State `results` (via `operator.add`) |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `plan` | `[]` | `["planned:langgraph edges"]` | `["planned:langgraph edges"]` |
| 2 | `search_docs`, `search_code` | `["planned:langgraph edges"]` | `["docs_hit"]`, `["code_hit"]` | `["planned:langgraph edges", "docs_hit", "code_hit"]` |
| 3 | `merge` | 3 items above | `["merged(3 items)"]` | `[..., "merged(3 items)"]` |
| 4 | *(none)* | — | Halts at `END` | Final output returned |

## 7. Important APIs, Classes, Methods & Parameters

### `builder.add_edge(start_key, end_key)`

```python
builder.add_edge(
    start_key: str | list[str],
    end_key: str,
)
```

- `start_key`: A single node name (or `START`), or a `list[str]` of upstream node names for a barrier fan-in join.
- `end_key`: A single target node name (or `END`).

### Related Routing APIs (Preview)

| Method / Type | Use Case |
| :--- | :--- |
| `builder.add_conditional_edges(source, path, path_map)` | Branch dynamically based on current state. |
| `Command(update={...}, goto="next_node")` | Update state and route from inside a node atomically (`langgraph.types`). |
| `Send("worker", {"item": x})` | Dynamic fan-out spawning $N$ parallel workers at runtime (`langgraph.types`). |
| `builder.add_node("merge", fn, defer=True)` | Delay `merge` until all other active branches finish (alternative to static barrier list when branches are conditional). |

## 8. Syntax & Code Explanations

In [code/01_basic_edges.py](./code/01_basic_edges.py):

```python
class TraceState(TypedDict):
    trace: Annotated[list[str], operator.add]
```

Each node appends a single marker (`["first"]`, `["second"]`, `["third"]`). Even in a sequential chain, `operator.add` turns each partial list return into an append operation rather than overwriting prior entries.

In [code/02_multiple_edges.py](./code/02_multiple_edges.py):

```python
builder.add_edge("plan", "search_docs")
builder.add_edge("plan", "search_code")
builder.add_edge(["search_docs", "search_code"], "merge")
```

Look closely at the third line: passing a **list** `["search_docs", "search_code"]` creates a true synchronization barrier (`NamedBarrierValue`) before `merge`. Both search nodes write to `results` in the same super-step, which succeeds because `results` uses `operator.add`.

## 9. Step-by-Step Implementation

1. Define state keys written by parallel nodes either as **distinct keys** (e.g., `docs_hits`, `code_hits`) or with a **reducer** (`Annotated[list[str], operator.add]`).
2. Add nodes with `builder.add_node(...)`.
3. Wire sequential steps with `builder.add_edge("a", "b")`.
4. To parallelize independent steps, add multiple outgoing edges from the common upstream node.
5. To rejoin parallel branches, pass the upstream list `builder.add_edge(["branch_1", "branch_2"], "join")`.
6. Inspect `app.get_graph().draw_mermaid()` to confirm there are no unintended dead-ends or premature merges.

## 10. Practical Examples

### Example A — Parallel Fan-Out Using Distinct Keys (No Reducer Needed)

```python
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class SearchState(TypedDict):
    query: str
    docs_result: str
    code_result: str
    summary: str


def search_docs(state: SearchState) -> dict[str, str]:
    return {"docs_result": f"docs match for '{state['query']}'"}


def search_code(state: SearchState) -> dict[str, str]:
    return {"code_result": f"code match for '{state['query']}'"}


def synthesize(state: SearchState) -> dict[str, str]:
    return {"summary": f"{state['docs_result']} | {state['code_result']}"}


builder = StateGraph(SearchState)
builder.add_node("search_docs", search_docs)
builder.add_node("search_code", search_code)
builder.add_node("synthesize", synthesize)

# Fan-out directly from START
builder.add_edge(START, "search_docs")
builder.add_edge(START, "search_code")

# Barrier fan-in waits for both independent searches
builder.add_edge(["search_docs", "search_code"], "synthesize")
builder.add_edge("synthesize", END)

app = builder.compile()
print(app.invoke({"query": "fan-in", "docs_result": "", "code_result": "", "summary": ""}))
```

### Example B — Fan-In Ordering Across Unequal Branches

When branch A has 1 node (`a1`) and branch B has 2 nodes (`b1 -> b2`), use:

```python
builder.add_edge(["a1", "b2"], "merge")
```

This ensures `merge` waits until both `a1` and `b2` finish—unlike two separate `add_edge` calls which would trigger `merge` twice.

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in the static audit environment where these notes were authored. The outputs below accurately illustrate what you will see when running with `langgraph>=1.0.0`.

**`code/01_basic_edges.py`:**
```text
{'trace': ['first', 'second', 'third']}
```

**`code/02_multiple_edges.py`:**
```text
{'query': 'langgraph edges', 'results': ['planned:langgraph edges', 'docs_hit', 'code_hit', 'merged(3 items)']}
```
*(Note: Because `search_docs` and `search_code` run concurrently in the same super-step, their results are combined atomically once the step completes. Within LangGraph's Pregel engine, writes from parallel tasks are collected in deterministic task-planning order, though you should not rely on implicit timing order for business logic.)*

**Example A (distinct keys):**
```text
{'query': 'fan-in', 'docs_result': "docs match for 'fan-in'", 'code_result': "code match for 'fan-in'", 'summary': "docs match for 'fan-in' | code match for 'fan-in'"}
```

## 12. Real-World Applications

- **Multi-source RAG:** Fan out a user query to vector search, keyword search, and SQL/API lookup concurrently, then fuse rankings in a `rerank` fan-in node.
- **Parallel Guardrails:** Run PII detection, toxicity check, and prompt-injection check in parallel before calling an expensive frontier model.
- **Multi-perspective Evaluation:** Draft an answer, then run factuality, tone, and policy reviewers in parallel and merge their critiques.
- **ETL / Document Ingestion:** Parse metadata, compute embeddings, and extract entities simultaneously for each document.

## 13. Advantages & Limitations

### Advantages
- Declarative parallelism without manual thread pools or `asyncio.gather()`.
- Built-in barrier synchronization via list-source `add_edge([...], target)`.
- Clean visual representation in Mermaid and ASCII exports.

### Limitations
- Static fan-out targets must be known at graph build time (use `Send` for dynamic runtime fan-out).
- If one parallel branch is gated by a *conditional* edge and skipped, a static barrier `add_edge([branch_a, branch_b], "merge")` will **never fire** because the skipped branch never signals completion—use `defer=True` on `merge` instead.
- All branches in a super-step wait on the slowest sibling before the next super-step starts.

## 14. Common Mistakes & Troubleshooting

| Symptom / Error | Root Cause | Fix |
| :--- | :--- | :--- |
| `InvalidUpdateError: At key 'results': Can receive only one value per step` | Two parallel nodes wrote to the same key with no reducer | Add `Annotated[list[...], operator.add]` or write to distinct keys. |
| `merge` node runs **twice** | Two separate `add_edge("a", "merge")` / `add_edge("b", "merge")` on unequal-length branches | Replace with single barrier `add_edge(["a", "b"], "merge")`. |
| `merge` node **never** runs | A branch in `add_edge(["a", "b"], "merge")` was skipped conditionally | Use `add_edge("a", "merge")`, `add_edge("b", "merge")`, and `add_node("merge", fn, defer=True)`. |
| `ValueError: Found edge starting at unknown node` | Typo in node name passed to `add_edge` | Ensure node is registered via `add_node` with the exact same string name. |
| Graph runs forever or hits `GraphRecursionError` | Static cycle created without a conditional exit | Guard cycles with `add_conditional_edges` (or `Command`) routing to `END`. |

## 15. Best Practices

- Prefer **distinct state keys** for heterogeneous parallel outputs (`docs_result`, `code_result`) and **list reducers** (`operator.add`) for homogeneous collections (`results`, `errors`, `logs`).
- Always use the list-source form `add_edge(["a", "b"], "merge")` for unconditional parallel joins.
- When joining **conditional** branches that might not all execute, use `add_node("merge", fn, defer=True)` instead of a strict barrier list.
- Avoid putting unnecessary nodes in sequence when they have no data dependency—fan them out to reduce end-to-end latency.
- Check every cycle has at least one reachable conditional exit to `END`.

## 16. Comparison with Related Concepts

| Pattern | When Decided | Parallelism | Handles Skipped Conditional Branches? |
| :--- | :--- | :--- | :--- |
| **Static Edge** `add_edge("a", "b")` | Build time | Sequential | N/A |
| **Fan-Out** multiple `add_edge("a", ...)` | Build time | Parallel (fixed targets) | N/A |
| **Fan-In Barrier** `add_edge(["a", "b"], "m")` | Build time | Synchronized join | No — waits for ALL listed nodes |
| **Deferred Join** `defer=True` | Runtime | Waits for all active waves | Yes — fires even if some branches skipped |
| **Conditional Edge** `add_conditional_edges` | Runtime | Single or multiple targets | Yes |
| **`Send` API** | Runtime | Dynamic map-reduce ($N$ targets) | Yes |

## 17. Key Takeaways

- Static edges (`add_edge("a", "b")`) compile to `EphemeralValue` trigger channels.
- Multiple outgoing edges from the same node trigger **parallel execution** in the next super-step.
- List-source edges (`add_edge(["a", "b"], "merge")`) compile to `NamedBarrierValue` joins, firing `merge` **once** after all upstream nodes complete.
- Parallel writes to the same key require a reducer (`Annotated[list[T], operator.add]`); otherwise, write to distinct keys.
- Use `defer=True` when joining branches where some branches may be conditionally skipped.

## 18. Interview Questions & Answers

**Q1: What is the difference between calling `add_edge("a", "m"); add_edge("b", "m")` versus `add_edge(["a", "b"], "m")`?**
> **A:** Separate edges trigger `"m"` whenever *either* upstream channel updates, so if branch `"a"` and branch `"b"` finish in different super-steps, `"m"` executes **twice**. The list form `add_edge(["a", "b"], "m")` compiles to a `NamedBarrierValue` channel that waits until **both** `"a"` and `"b"` have completed before firing `"m"` exactly once.

**Q2: What happens if a parallel fan-out feeds two nodes that both update an unannotated `results: list[str]` field?**
> **A:** LangGraph raises `InvalidUpdateError` at the end of that super-step because unannotated fields become `LastValue` channels accepting only a single write per step. Fix it by adding a reducer (`Annotated[list[str], operator.add]`) or giving each branch its own output key.

**Q3: Why might a static barrier edge `add_edge(["a", "b"], "merge")` hang or fail to trigger `"merge"`?**
> **A:** If `"a"` or `"b"` lies behind a conditional edge that does not run on a given input, that branch never signals the `NamedBarrierValue`, so `"merge"` is never scheduled and the graph stops early without running `"merge"`. Use `add_node("merge", merge, defer=True)` with individual incoming edges instead.

**Q4: Can two nodes executed via fan-out in the same super-step read each other's returned updates?**
> **A:** No. In Pregel BSP execution, every node scheduled in the same super-step receives the exact same frozen snapshot from the *previous* super-step. Their updates are merged only after all nodes in the step complete.

**Q5: When should you use `Send` instead of static fan-out edges?**
> **A:** Static fan-out edges require knowing every target node at compile time (e.g., always search docs + code). When the number of parallel tasks depends on runtime data—such as summarizing a dynamic list of $N$ retrieved documents—use `Send("summarize_one", {"doc": d})` from a conditional edge.

**Q6: How do you safely add a cyclic edge (`draft -> review -> draft`)?**
> **A:** Never wire an unconditional static cycle (`add_edge("review", "draft")`) because it runs until `GraphRecursionError`. Always route out of `review` via `add_conditional_edges` (or `Command`) with an explicit termination condition leading to `END` and a bounded retry/iteration counter in state.

## 19. Official Documentation & References

- [LangGraph Edges](https://docs.langchain.com/oss/python/langgraph/graph-api#edges)
- [Graph API Guide](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Thinking in LangGraph](https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

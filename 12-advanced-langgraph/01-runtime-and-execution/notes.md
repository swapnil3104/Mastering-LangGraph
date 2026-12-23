# Notes — Runtime and Execution

> Module: **12 — Advanced LangGraph** | Subtopic: **01 — Runtime and Execution**

---

## 1. Introduction

When you call `builder.compile()`, LangGraph translates your declarative `StateGraph` into an executable **`CompiledStateGraph`**, which is a subclass of LangGraph's **`Pregel`** runtime engine. Understanding this runtime is the single highest-leverage skill in advanced LangGraph engineering: it explains why parallel nodes never see each other's partial writes mid-step, why loops terminate or raise `GraphRecursionError`, where checkpoints are actually committed, and how streaming, interrupts, and time travel all fall out of the same clean execution loop.

## 2. What Is the Concept

LangGraph's runtime implements Google's **Pregel** bulk-synchronous parallel (BSP) computation model adapted for stateful agent workflows (inspired by both Pregel and Apache Beam's channel/trigger model). Computation proceeds in **discrete synchronous rounds called supersteps**. In each superstep, all active nodes run logically in parallel against an **immutable snapshot** of state from the end of the previous superstep. When every scheduled node completes, their emitted state updates are merged through **channels** (using default overwrite or reducer logic) at a **synchronization barrier**, a checkpoint is optionally persisted, and the next superstep is planned.

## 3. Why It Is Important

- **Predictable Concurrency:** Because reads come from a frozen snapshot and writes commit atomically at the barrier, parallel branches cannot suffer torn reads or mid-node race conditions.
- **Built-In Inspectability:** Every superstep produces a well-defined boundary, enabling exact replay, time travel, and human-in-the-loop pause/resume.
- **Reliable Loop Governance:** Cycles are first-class citizens, and `recursion_limit` provides a hard upper bound on the number of supersteps so runaway agents fail loudly instead of burning tokens forever.
- **Debugging Clarity:** Bugs like "why didn't Node B see Node A's update in the same step?" or "why did my graph stop early?" become obvious once you visualize superstep boundaries.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Pregel Engine** | The low-level execution loop behind `CompiledStateGraph` and Functional API workflows. |
| **Superstep** | One complete discrete iteration of **Plan → Execute → Update** across all currently active nodes. |
| **Channel** | The internal state container backing each schema key (e.g., `LastValue`, `BinaryOperatorAggregate`, `Topic`, `EphemeralValue`). |
| **Barrier (Commit Point)** | The end-of-superstep synchronization step where all node writes are reduced into the next state snapshot. |
| **Trigger / Subscription** | The rule connecting a channel update to downstream nodes that must run in the next superstep. |
| **Task** | A single scheduled invocation of a node (or subgraph/dynamic `Send` target) within a superstep. |
| **Checkpoint** | A persisted snapshot of all channel values, channel versions, and pending writes at a superstep boundary. |
| **`recursion_limit`** | Maximum number of supersteps allowed in a single run (default: `25`). Exceeding it raises `GraphRecursionError`. |

## 5. How It Works Internally

Each invocation (`invoke`, `ainvoke`, `stream`, `astream`) runs the following loop inside `Pregel`:

1. **Initialization (Step -1 / Input Write):** Input payload is written to the input channels (`__start__`). If a `checkpointer` is attached and a `thread_id` exists, the runtime loads the latest checkpoint first and merges new input (or resumes from a pending interrupt via `Command(resume=...)`).
2. **Plan Phase:** The engine inspects which channels changed since the last step and determines every node subscribed to those channels (plus any explicit `Send` or `Command(goto=...)` tasks queued by the prior step). If no tasks are scheduled, execution halts and returns the output snapshot.
3. **Recursion Guard:** Before executing, the engine checks whether the step count exceeds `config["recursion_limit"]`. If so, it raises `GraphRecursionError`.
4. **Execute Phase:** All planned tasks for the current superstep run (concurrently via thread pool for sync or `asyncio` tasks for async, bounded by `max_concurrency`). Every task receives the **same frozen snapshot** of state from the start of the superstep.
5. **Update Phase (Barrier):** As tasks finish, their return dicts (and `Command.update` payloads) are collected. Once all tasks in the superstep finish without unhandled error, the engine applies every write to its target channel (invoking reducers if defined). Only *after* the barrier completes do the new values become visible.
6. **Persist Phase:** Depending on `durability` (`"sync"`, `"async"`, or `"exit"`), the checkpointer stores the updated channel values and versions, advancing to the next superstep.

> **Important Nuance:** If one parallel node fails inside a superstep after a sibling node succeeds, pending writes from the succeeded sibling are recorded by the checkpointer (when durable) so recovery/replay does not necessarily have to repeat unrelated completed work.

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    START_IN(["invoke(input, config)"]) --> LOAD["Load Latest Checkpoint (if checkpointer + thread_id)"]
    LOAD --> WRITE_IN["Write Input to Start Channels"]
    WRITE_IN --> PLAN["PLAN: Find Triggered Nodes / Queued Send & Command Tasks"]
    PLAN --> CHECK_EMPTY{"Any Tasks Scheduled?"}
    CHECK_EMPTY -- No --> DONE(["Return Final State Output"])
    CHECK_EMPTY -- Yes --> CHECK_REC{"Step > recursion_limit?"}
    CHECK_REC -- Yes --> ERR(["Raise GraphRecursionError"])
    CHECK_REC -- No --> EXEC["EXECUTE: Run Superstep Tasks on Frozen Snapshot"]
    EXEC --> BARRIER["UPDATE BARRIER: Apply All Writes via Channel Reducers"]
    BARRIER --> PERSIST["PERSIST: Write Checkpoint (sync / async / exit)"]
    PERSIST --> PLAN
```

## 7. Important APIs, Classes, Methods & Parameters

- **`StateGraph(state_schema, context_schema=..., input_schema=..., output_schema=...)`**: Builder that compiles edges and reducers into a Pregel graph.
- **`builder.compile(checkpointer=..., store=..., cache=..., interrupt_before=..., interrupt_after=..., name=...)`**: Produces a `CompiledStateGraph` (`Pregel` subclass).
- **`graph.invoke(input, config=..., context=..., durability=...)`**: Synchronous execution returning the final state dictionary (or output schema dict).
- **`graph.stream(input, config=..., stream_mode=..., subgraphs=..., durability=...)`**: Yields events per superstep/token/custom write; `stream_mode="debug"` exposes raw task scheduling and checkpoint records.
- **`config` (`RunnableConfig`)**:
  - `configurable={"thread_id": "..."}`: Identifies the checkpoint lineage.
  - `recursion_limit: int = 25`: Caps total supersteps executed in one run.
  - `max_concurrency: int | None`: Caps concurrent tasks within a superstep.
- **`graph.get_state(config)` / `graph.get_state_history(config)`**: Returns `StateSnapshot` objects containing `.values`, `.next`, `.config`, `.metadata` (including `step`, `source`, `writes`), and `.tasks`.
- **`langgraph.errors.GraphRecursionError`**: Raised when superstep count exceeds `recursion_limit`.
- **`graph.get_graph()`**: Returns the drawable graph topology (nodes, edges, conditional edges) independent of runtime state.

## 8. Syntax & Code Explanations

```python
from typing import Annotated, TypedDict
import operator
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import GraphRecursionError

class ExecState(TypedDict):
    value: int
    # BinaryOperatorAggregate channel: appends across supersteps & parallel nodes
    log: Annotated[list[str], operator.add]

def branch_a(state: ExecState) -> dict:
    # Sees ONLY state committed BEFORE this superstep
    return {"log": [f"A saw value={state['value']}"]}

def branch_b(state: ExecState) -> dict:
    # Cannot see branch_a's write during the same superstep
    return {"log": [f"B saw value={state['value']}"]}

builder = StateGraph(ExecState)
builder.add_node("branch_a", branch_a)
builder.add_node("branch_b", branch_b)
builder.add_edge(START, "branch_a")
builder.add_edge(START, "branch_b")
builder.add_edge("branch_a", END)
builder.add_edge("branch_b", END)

graph = builder.compile(checkpointer=InMemorySaver())
```

- `value: int` has no reducer, so it uses a `LastValue` channel. Writing to it from **both** `branch_a` and `branch_b` in the same superstep would raise `InvalidUpdateError` (`At key 'value': Can receive only one value per step`).
- `log: Annotated[list[str], operator.add]` uses a `BinaryOperatorAggregate` channel, so both branches can safely write simultaneously; the barrier concatenates their lists deterministically.

## 9. Step-by-Step Implementation

1. Define a `TypedDict` state schema, adding `Annotated[T, reducer]` to any key that may receive multiple writes in a single superstep.
2. Write pure (or cleanly isolated) node functions that read from `state` and return **partial dicts** containing only the keys they update.
3. Wire topology with `add_node`, `add_edge`, and `add_conditional_edges` (or `Command`).
4. Compile with `InMemorySaver()` when you want to inspect `StateSnapshot` history after execution.
5. Pass `config={"configurable": {"thread_id": "..."}, "recursion_limit": N}` on execution.
6. Iterate `graph.get_state_history(config)` to verify exact step progression, and test edge cases like hitting `recursion_limit`.

## 10. Practical Examples

See the complete offline runnable script at [`code/01_runtime_and_execution.py`](./code/01_runtime_and_execution.py), which demonstrates:

1. A **diamond fan-out/fan-in** graph verifying frozen snapshot visibility inside a superstep.
2. Inspecting every `StateSnapshot` (`metadata["step"]`, `next`, `values`) from `get_state_history`.
3. A **bounded loop** showing `recursion_limit` enforcement and catching `GraphRecursionError`.
4. Tracing raw runtime events via `stream_mode="debug"`.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== 1. Diamond Fan-Out / Superstep Visibility ===
Final value: 11
Log entries: ['init:1', 'branch_a saw value=1 (log_len=1)', 'branch_b saw value=1 (log_len=1)', 'join saw value=1 (log_len=3)']

=== 2. Checkpoint History (newest -> oldest) ===
step= 3 | next=() | value=11
step= 2 | next=('join',) | value=1
step= 1 | next=('branch_a', 'branch_b') | value=1
step= 0 | next=('init',) | value=0
step=-1 | next=('__start__',) | value=None

=== 3. Recursion Limit Enforcement ===
Caught expected GraphRecursionError at limit=4!
All assertions passed.
```

## 12. Real-World Applications

- **Audit & Compliance Pipelines:** Every superstep forms an immutable checkpoint, letting auditors prove exactly which inputs triggered each automated decision.
- **Parallel Enrichment Services:** Fan out lookups to CRM, billing, and risk-scoring nodes in one superstep without manual locking.
- **Autonomous Agent Safeguards:** Enforcing strict `recursion_limit` values caps maximum LLM reasoning turns and prevents runaway API bills.
- **Deterministic Replay Testing:** Capturing exact superstep boundaries enables regression testing against frozen snapshots.

## 13. Advantages & Limitations

**Advantages**
- Eliminates race conditions between parallel nodes via immutable superstep snapshots.
- Unifies normal execution, streaming, checkpointing, interrupts, and time travel under one engine.
- Clean separation of topology definition (`StateGraph`) from runtime execution (`Pregel`).

**Limitations**
- Every superstep waits for the **slowest** task in that superstep before the barrier commits (straggler effect).
- Keys without reducers (`LastValue`) cannot accept multiple concurrent writes in the same superstep.
- Large state objects copied/serialized at every checkpoint can increase latency and storage costs.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Two parallel nodes update a plain `str`/`int` key | `InvalidUpdateError: Can receive only one value per step` | Add a reducer via `Annotated[T, reducer]` or write to separate keys. |
| Returning the entire `state` dict from a node | Accidental overwrites or `InvalidUpdateError` on untouched keys | Return only the **partial dict** of keys modified by the node. |
| Mutating a nested list/dict in place inside a node | Subtle cross-branch corruption or stale cache hits | Treat `state` as read-only; construct and return new objects. |
| Unbounded retry/reflection loop | Hits default `recursion_limit=25` and crashes | Track an explicit attempt counter in state and route to fallback before the limit. |
| Forgetting `thread_id` with a checkpointer | `ValueError` at runtime | Always pass `config={"configurable": {"thread_id": "..."}}`. |

## 15. Best Practices

- **Model nodes as pure transformations** of snapshot → partial state delta.
- **Keep `state` small and JSON/msgpack-serializable**; store heavy blobs outside state and pass IDs/references.
- **Always set an explicit `recursion_limit`** tuned to your workflow (e.g., `max_steps = 2 * expected_turns + 4`) alongside domain-level loop counters.
- **Use `stream_mode="debug"` in staging** to verify you aren't accidentally triggering extra supersteps or duplicate nodes.

## 16. Comparison with Related Concepts

| Aspect | Pregel Runtime (`StateGraph`) | Functional API (`@entrypoint`/`@task`) | Plain Python / Asyncio |
| :--- | :--- | :--- | :--- |
| Control Flow | Declarative nodes, edges & supersteps | Imperative Python (`if`, `for`, `await`) | Imperative Python |
| Parallelism | Implicit per superstep barrier | Explicit future fan-out (`task(...)`) | Manual `asyncio.gather` |
| State Visibility | Frozen snapshot per superstep | Standard lexical variables | Shared mutable memory risk |
| Checkpointing | Automatic at every superstep boundary | Automatic per `@task` return & entrypoint | Must build manually |
| Best Fit | Visualizable graphs, multi-agent topologies, strict governance | Linear/looping logic where graph boilerplate adds little value | Tiny stateless scripts |

## 17. Key Takeaways

1. A compiled `StateGraph` is a **Pregel BSP engine** advancing in **Plan → Execute → Update → Persist** supersteps.
2. Parallel nodes see the **same frozen snapshot**; updates only become visible *after* the superstep barrier commits.
3. Unreduced keys (`LastValue`) allow **at most one write per superstep**; concurrent writes require a reducer.
4. `recursion_limit` counts supersteps and raises `GraphRecursionError` when exceeded.
5. `get_state_history` and `stream_mode="debug"` expose every internal boundary cleanly for debugging.

## 18. Interview Questions & Answers

1. **Q: Why can't Node B read Node A's update when both run in parallel from `START`?**
   **A:** LangGraph executes each superstep over an immutable snapshot committed at the previous barrier. Node A's and Node B's writes are collected and applied only during the Update Phase at the end of the superstep, preventing order-dependent race conditions.

2. **Q: What happens internally when two parallel nodes return `{"status": "done"}` for a plain `status: str` state key?**
   **A:** A plain key is backed by a `LastValue` channel, which enforces at most one update per superstep. The Update Phase raises `InvalidUpdateError` unless you attach a reducer (via `Annotated[str, reducer]`) or write to distinct keys.

3. **Q: How does `recursion_limit` relate to loops vs. linear steps?**
   **A:** `recursion_limit` caps the **total number of supersteps** executed in a single invocation, not just loop iterations. A 10-node linear pipeline already consumes ~10 supersteps, so setting `recursion_limit` too low breaks even acyclic graphs.

4. **Q: What is the difference between `step=-1` and `step=0` in `get_state_history`?**
   **A:** `step=-1` is the initial checkpoint created right before applying the user's input (`next=('__start__',)`). `step=0` captures the state right after the input is written to the start channels and before the first user node executes.

5. **Q: What is the "straggler problem" in a Pregel runtime, and how do you mitigate it?**
   **A:** Because the Update Phase barrier waits for every task in a superstep to finish before planning the next step, one slow API call delays all fast siblings. Mitigation strategies include per-node timeouts, breaking heavy pipelines into asynchronous background jobs, or using independent subgraphs where appropriate.

## 19. Official Documentation & References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence & Checkpointers](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

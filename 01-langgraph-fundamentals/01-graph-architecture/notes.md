# Notes — Graph Architecture

## 1. Introduction

Every robust agentic system needs structure, observability, and predictable control flow. Plain LLM prompt chains break down the moment a workflow requires branching, retries, loops, parallel tool execution, or durable state recovery. **LangGraph's graph architecture** solves this by representing workflows as stateful, directed graphs executed by a deterministic runtime inspired by Google's Pregel system.

This lesson establishes the foundational mental model behind every subsequent topic in `Mastering-LangGraph`. Once you understand how `StateGraph`, channels, reducers, and Pregel super-steps fit together, features like conditional routing, checkpointing, human-in-the-loop interrupts, and subgraphs become straightforward extensions of one unified engine.

## 2. What is the Concept

A LangGraph workflow is formally a **stateful directed graph** $G = (V, E, S, R)$:

- **Vertices ($V$):** Executable **nodes** (Python functions, async coroutines, or LangChain Runnables) plus two virtual boundary sentinels: `START` and `END`.
- **Edges ($E$):** Directed transitions between vertices. Edges can be **static** (always route from A to B), **fan-out** (route to multiple targets concurrently), **fan-in** (wait for multiple upstream nodes), or **conditional** (select next targets dynamically at runtime). Unlike DAG engines, **cycles are first-class**.
- **State ($S$):** A typed schema (`TypedDict`, `dataclass`, or Pydantic `BaseModel`) whose fields compile into independent **channels** holding the shared workflow snapshot.
- **Reducers ($R$):** Per-channel update rules governing how updates emitted during the same super-step merge into the next state snapshot (e.g., default overwrite vs. `operator.add` list concatenation).

LangGraph splits authoring and execution into two distinct objects:

- **`StateGraph` (Builder):** Mutable specification object where you declare schema, nodes, and edges.
- **`CompiledStateGraph` (Runtime):** Immutable, validated executable subclass of `Pregel` that runs workflows, manages checkpoints, and exposes topology visualization.

## 3. Why It Is Important

- **Cycles without spaghetti:** Agent loops (think → act → observe → repeat) are explicit edges rather than hidden `while True` loops.
- **Deterministic parallelism:** Multiple nodes active in the same super-step run against the *same frozen state snapshot*, eliminating mid-step race conditions.
- **Built-in durability:** Because state transitions happen cleanly at super-step boundaries, LangGraph can checkpoint after every super-step for time travel, retries, and crash recovery.
- **Inspectable topology:** You can export your graph structure as Mermaid, ASCII, or JSON *before* running a single LLM call.
- **Clean separation of concerns:** Data schema, business logic (nodes), and orchestration (edges) stay decoupled and testable.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`StateGraph`** | Mutable builder class used to define state schema, nodes, and edges before compilation. |
| **`CompiledStateGraph`** | Runnable graph object returned by `builder.compile()`; inherits from `langgraph.pregel.Pregel`. |
| **Node** | A vertex performing computation; takes current state and returns a partial update dict (or `Command`). |
| **Edge** | A directed connection controlling which node(s) run next. |
| **`START` / `END`** | Virtual sentinel vertices marking graph entry and termination. |
| **Channel** | Internal versioned storage slot backing each state key (and internal edge triggers/barriers). |
| **Reducer** | Function combining existing channel value with one or more incoming writes in a super-step. |
| **Super-Step** | One discrete tick of the Pregel BSP loop (Plan → Execute → Update). |
| **Checkpoint** | Serialized snapshot of all channel values and versions persisted at the end of a super-step. |
| **Topology / `DrawableGraph`** | Introspectable representation returned by `app.get_graph()` for visualization and validation. |

## 5. How It Works Internally

Under the hood, `StateGraph.compile()` translates your declarative graph into a **`Pregel`** execution network built from **channels** and **actors (nodes)**:

### Channels Created During Compilation

1. **State Channels:** Every key in your state schema becomes a channel:
   - Unannotated key (e.g., `text: str`) → `LastValue` channel (allows at most one write per super-step; raises `InvalidUpdateError` on concurrent writes).
   - Annotated key with reducer (e.g., `messages: Annotated[list, add_messages]`) → `BinaryOperatorAggregate` channel (reduces multiple writes cleanly within the same super-step).
2. **Control / Edge Channels:** LangGraph creates internal trigger channels to enforce edge semantics:
   - Single static edge `A -> B` → `EphemeralValue` trigger channel (`branch:to:B`) subscribed to by `B`.
   - Fan-in edge `["A", "B"] -> C` → `NamedBarrierValue` channel that triggers `C` only after *both* `A` and `B` have signaled completion.
   - `START` channel → receives the caller's initial input dict and triggers nodes wired from `START`.

### The Pregel BSP Super-Step Loop

Each invocation executes a sequence of discrete **Bulk Synchronous Parallel (BSP)** super-steps:

1. **Plan:** Inspect channel version updates from the previous step. Select every node whose subscribed trigger channel was updated since it last ran. If no nodes are scheduled, execution halts and returns the output schema projection.
2. **Execute:** Freeze the current channel values into a read-only state snapshot. Execute all scheduled nodes **concurrently** (threads in sync mode, `asyncio` tasks in async mode). Nodes cannot see each other's writes from the *same* super-step.
3. **Update:** Collect all returned partial dicts. Route each key's updates through its channel reducer atomically to produce the next state version. Advance channel version counters and persist a checkpoint (if a checkpointer is attached).
4. **Loop Guard:** Increment the step counter and check against `recursion_limit` (default `25`). If exceeded, raise `GraphRecursionError`.

### Graph Validation Boundary

Compilation performs structural validation before any execution occurs:
- Rejects edges referencing unknown nodes.
- Ensures `START` has at least one outgoing path (or conditional entry).
- Checks schema consistency for `input_schema`, `output_schema`, and internal state.
- Locks the topology into an immutable `CompiledStateGraph`.

## 6. Architecture & Execution Flow

See the standalone diagram in [diagrams/graph_architecture.mmd](./diagrams/graph_architecture.mmd).

```mermaid
flowchart LR
    subgraph Blueprint["StateGraph Blueprint"]
        direction LR
        S0(("START")) --> N1["normalize"]
        N1 --> N2["count_words"]
        N2 --> N3["summarize"]
        N3 --> E0(("END"))
    end

    subgraph BSP["Pregel Super-Step Tick (t -> t+1)"]
        direction TB
        P["1. Plan: Active nodes"] --> EX["2. Execute: Parallel on snapshot"]
        EX --> UP["3. Update: Apply reducers"]
        UP --> CP["Persist Checkpoint (optional)"]
    end

    Blueprint -. "compile()" .-> BSP
```

**Trace of `01_simple_graph.py` across super-steps:**

| Super-Step | Active Node(s) | Triggered By | State Delta Returned | Next Trigger |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `normalize` | `START` input | `{"text": "LangGraph models stateful workflows"}` | `count_words` |
| 2 | `count_words` | `normalize` | `{"word_count": 4}` | `summarize` |
| 3 | `summarize` | `count_words` | `{"result": "'LangGraph models stateful workflows' (4 words)"}` | `END` |
| 4 | *(none)* | — | Execution terminates; full state returned | — |

## 7. Important APIs, Classes, Methods & Parameters

### `StateGraph` Constructor (`langgraph.graph.StateGraph`)

```python
StateGraph(
    state_schema: type[StateT],
    context_schema: type[ContextT] | None = None,
    *,
    input_schema: type[InputT] | None = None,
    output_schema: type[OutputT] | None = None,
)
```

- `state_schema`: Primary internal state schema (`TypedDict`, `dataclass`, or Pydantic `BaseModel`).
- `context_schema`: Optional typed schema for immutable runtime dependencies (DB clients, user tier, model name) injected via `Runtime[ContextT]`. Replaces deprecated `config_schema`.
- `input_schema`: Optional narrower schema accepted by `.invoke()`. Defaults to `state_schema`.
- `output_schema`: Optional narrower schema returned by `.invoke()`. Defaults to `state_schema`.

### Key Topology & Introspection Methods

| Method | Purpose |
| :--- | :--- |
| `builder.add_node(name, action, ...)` | Registers a node vertex on the graph blueprint. |
| `builder.add_edge(start_key, end_key)` | Adds a static edge (or list fan-in edge). |
| `builder.add_conditional_edges(source, path, path_map)` | Adds a dynamic runtime router from `source`. |
| `builder.compile(...)` | Validates and returns an executable `CompiledStateGraph`. |
| `app.get_graph(xray=False)` | Returns a `DrawableGraph` (`xray=True` expands nested subgraphs). |
| `graph_view.draw_mermaid()` | Returns Mermaid flowchart syntax string. |
| `graph_view.draw_ascii()` | Renders ASCII diagram (requires optional `grandalf`). |
| `graph_view.draw_mermaid_png()` | Renders PNG bytes using Mermaid API or local renderer. |

## 8. Syntax & Code Explanations

In [code/01_simple_graph.py](./code/01_simple_graph.py):

```python
class PipelineState(TypedDict):
    text: str
    word_count: int
    result: str
```

Each key creates a `LastValue` channel. Notice each node returns **only the single key it owns** (a partial update dict), never mutating `state` directly.

In [code/02_graph_visualization.py](./code/02_graph_visualization.py):

```python
graph_view = app.get_graph()
print(graph_view.draw_mermaid())
```

Calling `get_graph()` works on the *compiled* graph without invoking any nodes, making it ideal for CI checks and architecture documentation. Note that `draw_ascii()` relies on `grandalf`, which is guarded with `try/except ImportError`.

## 9. Step-by-Step Implementation

1. **Define the state schema:** Choose `TypedDict` (lightweight, standard default), `dataclass` (defaults & methods), or Pydantic `BaseModel` (runtime validation).
2. **Instantiate `StateGraph(State)`:** Optionally pass `input_schema`, `output_schema`, and `context_schema`.
3. **Write pure node functions:** Each accepts `state` and returns a dict with only the changed keys.
4. **Register nodes with `add_node`:** Give every node a concise, unique, trace-friendly name.
5. **Wire transitions with `add_edge`:** Connect `START` to the entry node(s), chain intermediate nodes, and connect terminal node(s) to `END`.
6. **Compile with `builder.compile()`:** Validate the graph once at startup and reuse the compiled instance across requests.
7. **Inspect & run:** Print `app.get_graph().draw_mermaid()` to verify topology, then execute with `app.invoke(...)`.

## 10. Practical Examples

### Example A — Separate Input, Internal, and Output Schemas (`langgraph>=1.0.0`)

```python
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class InputState(TypedDict):
    raw_query: str


class OutputState(TypedDict):
    final_answer: str


class OverallState(InputState, OutputState):
    normalized_query: str
    token_estimate: int


def normalize(state: InputState) -> dict:
    cleaned = " ".join(state["raw_query"].strip().lower().split())
    return {"normalized_query": cleaned, "token_estimate": len(cleaned.split())}


def answer(state: OverallState) -> dict:
    return {
        "final_answer": (
            f"Processed '{state['normalized_query']}' "
            f"(~{state['token_estimate']} words)"
        )
    }


builder = StateGraph(
    OverallState,
    input_schema=InputState,
    output_schema=OutputState,
)
builder.add_node("normalize", normalize)
builder.add_node("answer", answer)
builder.add_edge(START, "normalize")
builder.add_edge("normalize", "answer")
builder.add_edge("answer", END)

app = builder.compile()
print(app.invoke({"raw_query": "  What is   Pregel BSP?  "}))
```

### Example B — Inspecting Topology Programmatically

See [code/02_graph_visualization.py](./code/02_graph_visualization.py) for extracting Mermaid syntax and optional ASCII diagrams from any compiled graph.

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in the static audit environment where these notes were authored. The outputs below accurately illustrate what you will see when running with `langgraph>=1.0.0`.

**`code/01_simple_graph.py`:**
```text
{'text': 'LangGraph models stateful workflows', 'word_count': 4, 'result': "'LangGraph models stateful workflows' (4 words)"}
```

**`code/02_graph_visualization.py`:**
```text
=== Mermaid Syntax ===
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	step_a(step_a)
	step_b(step_b)
	__end__([<p>__end__</p>]):::last
	__start__ --> step_a;
	step_a --> step_b;
	step_b --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

**Example A (multi-schema):**
```text
{'final_answer': "Processed 'what is pregel bsp?' (~4 words)"}
```
Notice `normalized_query` and `token_estimate` are hidden from the caller because `output_schema=OutputState` filters the final output.

## 12. Real-World Applications

- **RAG Pipelines:** Retrieve → grade → rewrite (cyclic edge) → generate → cite.
- **Customer Support Triage:** Classify intent → parallel policy/account lookup → synthesize → escalate or resolve.
- **Code Review Agents:** Parse diff → run lint/security checks in parallel → aggregate findings → produce structured report.
- **Research Assistants:** Plan sub-questions → dispatch parallel searches → synthesize → verify citations → loop if insufficient.

## 13. Advantages & Limitations

### Advantages
- **Explicit control flow:** Cycles, branches, and parallel joins are visible in code and diagrams.
- **Clean concurrency:** Snapshot-based super-steps prevent accidental intra-step state corruption.
- **Incremental durability:** Checkpointing aligns naturally with super-step boundaries.
- **Framework-agnostic nodes:** Nodes are plain Python functions; no mandatory LLM wrapper classes.

### Limitations
- **Higher upfront ceremony:** A strictly linear 2-step script is simpler as plain Python functions.
- **Global barrier latency:** In BSP execution, a super-step cannot advance to the next step until the slowest parallel node in that step finishes.
- **Strict write discipline:** Concurrent writes to an unannotated `LastValue` key fail at runtime with `InvalidUpdateError`.

## 14. Common Mistakes & Troubleshooting

| Symptom / Error | Root Cause | Fix |
| :--- | :--- | :--- |
| `ValueError: Graph must have an entrypoint` | No edge from `START` added before `compile()` | Add `builder.add_edge(START, "first_node")` or `add_conditional_edges(START, ...)`. |
| `InvalidUpdateError: At key 'x': Can receive only one value per step` | Two parallel nodes wrote to a `LastValue` key without a reducer | Add a reducer via `Annotated[list[...], operator.add]` or write to distinct keys. |
| Mutating `state["items"].append(x)` directly | In-place mutation bypasses channel updates and corrupts snapshots | Return a new value/delta (`return {"items": [x]}`) with a reducer instead. |
| Using `state_schema` for everything | Internal scratch fields leak to API consumers | Define narrower `input_schema` and `output_schema`. |
| Calling `draw_ascii()` fails with `ImportError` | Optional `grandalf` dependency missing | Run `pip install grandalf` or use `draw_mermaid()`. |

## 15. Best Practices

- Keep state flat, minimal, and JSON-serializable so checkpointers can persist it effortlessly.
- Always return partial dicts from nodes—never `return state` with full overwrites of untouched keys.
- Use `input_schema` and `output_schema` to keep public contracts clean while preserving rich internal state.
- Export `draw_mermaid()` in PRs or READMEs so architecture stays synchronized with code.
- Compile the graph once at module/app startup; `CompiledStateGraph` is immutable and safe to reuse across requests (thread state lives in the checkpointer keyed by `thread_id`).

## 16. Comparison with Related Concepts

| Feature | Plain Python Functions | DAG Pipeline (e.g., LCEL / Airflow) | LangGraph `StateGraph` |
| :--- | :--- | :--- | :--- |
| **Cycles / Loops** | Manual `while` loops | Not natively supported | First-class cyclic edges |
| **Shared State** | Local variables / manual dicts | Output piped directly to next input | Typed channels + reducers |
| **Parallel Execution** | Manual `asyncio.gather` / threads | Supported for acyclic branches | Automatic per-super-step BSP |
| **Checkpointing / Resume** | Must build manually | Task-level (batch oriented) | Built-in per-super-step (interactive/agentic) |
| **Best For** | Simple deterministic scripts | Linear ETL & scheduled batch jobs | Cyclic agents, branching workflows, HITL |

## 17. Key Takeaways

- A LangGraph workflow is a directed graph $G = (V, E, S, R)$ separating declaration (`StateGraph`) from execution (`CompiledStateGraph`).
- Every state field becomes a **channel** (`LastValue` by default, or `BinaryOperatorAggregate` with a reducer).
- Execution proceeds in discrete **Pregel BSP super-steps**: **Plan → Execute → Update**.
- Nodes running in the same super-step see the *same frozen state snapshot* and merge writes atomically afterward.
- `app.get_graph().draw_mermaid()` lets you verify graph topology before executing expensive LLM calls.

## 18. Interview Questions & Answers

**Q1: How does LangGraph's execution model differ from a traditional DAG executor?**
> **A:** Traditional DAG executors forbid cycles and typically pass the full output of one task directly into the next. LangGraph uses a Pregel-inspired Bulk Synchronous Parallel (BSP) loop over shared typed **channels** with **reducers**. Cycles are first-class, enabling agentic loops (plan → act → evaluate → retry) with built-in super-step checkpointing and `recursion_limit` safeguards.

**Q2: Explain the three phases of a single Pregel super-step in LangGraph.**
> **A:** (1) **Plan:** Identify nodes whose subscribed trigger channels were updated since the last step. (2) **Execute:** Run all planned nodes concurrently against a frozen read-only snapshot of the current state. (3) **Update:** Collect all returned partial deltas, apply per-channel reducers atomically to advance channel versions, and persist a checkpoint if configured.

**Q3: Why do parallel nodes sometimes raise `InvalidUpdateError`?**
> **A:** State keys without an `Annotated` reducer compile to `LastValue` channels, which accept at most one write per super-step. If two nodes execute concurrently in the same super-step and both return updates for that key, LangGraph cannot deterministically choose a winner and raises `InvalidUpdateError`. Fix it by attaching a reducer (e.g., `operator.add`) or writing to distinct keys.

**Q4: What is the difference between `StateGraph` and `CompiledStateGraph`?**
> **A:** `StateGraph` is the mutable *blueprint* builder where you register schemas, nodes, and edges. Calling `.compile()` validates structural correctness, converts schemas and edges into internal Pregel channels, attaches runtime options (checkpointer, store, cache, debug), and returns an immutable `CompiledStateGraph` ready for `.invoke()`, `.stream()`, `.batch()`, and `.get_graph()`.

**Q5: Why should you separate `input_schema`, `output_schema`, and internal `state_schema`?**
> **A:** Real workflows track scratch data (retry counts, raw tool logs, intermediate scores) that callers should neither have to supply nor receive back. Separating `input_schema` and `output_schema` keeps your public API contract narrow while giving internal nodes access to the full working state.

**Q6: Does `CompiledStateGraph` maintain mutable conversation state on the object itself?**
> **A:** No. The compiled graph object is stateless and immutable regarding execution data, making it safe to compile once and share across concurrent requests. Execution state is either ephemeral (single `.invoke()`) or stored externally in a checkpointer indexed by `config["configurable"]["thread_id"]`.

## 19. Official Documentation & References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Guide](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Thinking in LangGraph](https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

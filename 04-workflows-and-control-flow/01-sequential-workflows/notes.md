# Notes — Sequential Workflows

> Module: **04 — Workflows & Control Flow** | Subtopic: **01 — Sequential Workflows**

---

## 1. Introduction

A **sequential workflow** executes a fixed, ordered sequence of processing steps where each node completes before the next begins. In LLM and data-engineering applications, sequential workflows—often called **prompt chaining** when nodes call language models—are the simplest, easiest to debug, and most predictable graph topology.

Even when building autonomous agents or complex multi-branch graphs, you almost always embed sequential segments for ingestion, normalization, validation, scoring, and formatting. Learning how LangGraph executes a simple chain gives you a rock-solid foundation for every advanced control-flow feature in this module.

---

## 2. What Is the Concept?

In LangGraph, a sequential workflow is a **linear directed acyclic graph (DAG)** constructed with `StateGraph`:

```
START -> node_a -> node_b -> node_c -> END
```

Every node is a Python callable that:
1. Receives the current graph state (typically a `TypedDict`, dataclass, or Pydantic model).
2. Performs a single cohesive transformation.
3. Returns a **partial dictionary** containing only the state keys it creates or updates.

LangGraph automatically merges each node's returned dictionary back into the shared state before invoking the next node along the static edge.

---

## 3. Why It Is Important

- **Decomposition & clarity:** Breaking a monolithic function into small, named nodes makes prompts, business rules, and side effects independently testable.
- **Built-in observability & checkpointing:** Every edge transition defines a superstep boundary where LangGraph can stream progress (`stream_mode="updates"`), persist checkpoints, or enable time-travel replay—something a single Python function cannot do automatically.
- **Controlled context windows:** In LLM pipelines, each sequential node can receive only the distilled fields it needs rather than carrying noisy raw inputs into downstream steps.
- **Safe foundation for growth:** You can start with a linear graph and later insert conditional branches, retries, human-in-the-loop interrupts, or parallel fan-outs without rewriting existing node logic.

---

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **`StateGraph`** | Builder class defining the state schema, nodes, and edges of a stateful workflow. |
| **`START`** | Virtual sentinel node representing the entry point of the graph where user input arrives. |
| **`END`** | Virtual sentinel node marking terminal completion of a graph execution path. |
| **Static Edge (`add_edge`)** | Unconditional directed transition `A -> B` executed whenever `A` finishes. |
| **Sequence (`add_sequence`)** | Convenience method that registers multiple nodes and links them sequentially in one call. |
| **Partial State Update** | Dictionary returned by a node containing only the keys to modify; omitted keys remain untouched. |
| **Superstep** | One discrete tick of the Pregel execution loop: run all active nodes, apply their updates, schedule successors. |
| **`input_schema` / `output_schema`** | Optional schemas restricting which keys callers pass in and which keys `invoke()` returns, while keeping internal fields private inside `state_schema`. |
| **State Overwrite (Default Channel)** | Without an `Annotated[..., reducer]`, returning a key replaces its previous value (`LastValue` channel). |

---

## 5. How It Works Internally

LangGraph compiles a `StateGraph` into a `CompiledStateGraph` backed by its **Pregel** runtime. For a linear graph `START -> clean -> analyze -> format -> END`:

1. **Initialization (Step 0):** Input passed to `graph.invoke(payload)` is validated/filtered through `input_schema` (if provided) and written to the graph's channels. The edge `START -> clean` triggers `clean`.
2. **Superstep 1:** `clean` receives the current channel snapshot, executes, and returns `{"cleaned_text": ...}`. The runtime writes that update to the `cleaned_text` channel (`LastValue`). Static edge `clean -> analyze` schedules `analyze`.
3. **Superstep 2:** `analyze` reads `cleaned_text` (and any other state keys it needs) and returns `{"word_count": ..., "keywords": ...}`. Static edge `analyze -> format` schedules `format`.
4. **Superstep 3:** `format` builds the final `report` string and returns `{"report": ...}`. Static edge `format -> END` marks no further runnable nodes.
5. **Finalization:** The runtime reads the final channel state, filters keys through `output_schema` (if defined), and returns the result dict.

Because each node runs in its own superstep:
- Node `B` always sees the committed updates from node `A`.
- If a checkpointer is attached, state is snapshotted between every step, so a crash in step 3 can resume from step 3 without re-running steps 1 and 2.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    S(["START"]) --> N1["normalize_text"]
    N1 -->|"cleaned_text"| N2["extract_metrics"]
    N2 -->|"word_count, keywords"| N3["build_summary"]
    N3 -->|"summary, word_count"| E(["END"])

    subgraph SchemaBoundaries["Schema Boundaries"]
        direction TB
        IN["input_schema: raw_text"]
        PRIV["internal state: cleaned_text, keywords"]
        OUT["output_schema: summary, word_count"]
    end
```

Key architectural insight: `cleaned_text` and `keywords` exist in the graph's internal `PipelineState` during execution, but `output_schema` ensures callers only receive the clean public contract (`summary`, `word_count`).

---

## 7. Important APIs, Classes, Methods & Parameters

### `StateGraph`
```python
from langgraph.graph import StateGraph, START, END

builder = StateGraph(
    state_schema=PipelineState,   # Full internal state schema
    input_schema=InputState,      # Optional: public keys accepted at invoke()
    output_schema=OutputState,    # Optional: public keys returned by invoke()
    context_schema=None,          # Optional: immutable runtime context (v1.0)
)
```

### `add_node`
- `builder.add_node(node_name: str, action: Callable)` — Registers a node function under an explicit name.
- `builder.add_node(action)` — Uses `action.__name__` as the node name.

### `add_edge`
- `builder.add_edge(start_key: str, end_key: str)` — Adds an unconditional transition from `start_key` (or `START`) to `end_key` (or `END`).

### `add_sequence`
- `builder.add_sequence(nodes: Sequence[Callable | tuple[str, Callable]])` — Registers each node and connects `nodes[i] -> nodes[i+1]` automatically. Note that you still connect `START -> first_node` and `last_node -> END` (or use `add_edge`).

### `compile` / `invoke` / `stream`
- `graph = builder.compile()` — Validates the graph topology (checks unreachable nodes, missing targets) and returns a `CompiledStateGraph`.
- `graph.invoke(input_dict)` — Runs until `END` and returns the final state (filtered by `output_schema`).
- `graph.stream(input_dict, stream_mode="updates")` — Yields `{node_name: partial_update}` after each superstep.

---

## 8. Syntax & Code Explanations

### Explicit `add_edge` Chaining
```python
builder = StateGraph(PipelineState)
builder.add_node("clean", clean_text)
builder.add_node("analyze", analyze_text)
builder.add_node("format", format_report)

builder.add_edge(START, "clean")
builder.add_edge("clean", "analyze")
builder.add_edge("analyze", "format")
builder.add_edge("format", END)
```
Use explicit `add_edge` when you want maximum readability in large graphs or when branches may soon attach to intermediate nodes.

### Concise `add_sequence` Chaining
```python
builder = StateGraph(PipelineState)
builder.add_sequence([
    ("clean", clean_text),
    ("analyze", analyze_text),
    ("format", format_report),
])
builder.add_edge(START, "clean")
builder.add_edge("format", END)
```
`add_sequence` reduces boilerplate for strictly linear segments. Notice each element can be a `(name, fn)` tuple or a bare callable `fn` (named `fn.__name__`).

### Returning Partial Updates (Do Not Mutate State In Place)
```python
# Preferred: return only modified/added keys
def clean_text(state: PipelineState) -> dict[str, str]:
    normalized = " ".join(state["raw_text"].strip().split())
    return {"cleaned_text": normalized}

# Avoid: mutating nested lists/dicts in place and returning the full state
```
Returning only changed keys prevents accidental overwrites when you later introduce parallel branches or checkpointers.

---

## 9. Step-by-Step Implementation

1. **Define state schemas:** Create `InputState`, `OutputState`, and `PipelineState` as `TypedDict` classes. Keeping `input_schema` and `output_schema` narrow enforces clean contracts.
2. **Write pure, single-responsibility node functions:** Each node reads only the fields it depends on and returns a dict with only the keys it computes.
3. **Construct the `StateGraph`:** Pass `PipelineState`, `input_schema=InputState`, and `output_schema=OutputState`.
4. **Wire nodes in sequence:** Either call `add_node` + `add_edge` or `add_sequence` + `START`/`END` edges.
5. **Compile and verify:** Call `builder.compile()`, run `graph.invoke(...)` with known inputs, and assert output keys and values.
6. **Inspect step-by-step execution:** Iterate over `graph.stream(..., stream_mode="updates")` to confirm each node fires in the intended order and emits only expected keys.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

See the full runnable offline example in [code/01_sequential_workflows.py](./code/01_sequential_workflows.py). Below is a compact illustration of a two-contract text processing pipeline:

```python
from typing import TypedDict
from langgraph.graph import START, END, StateGraph


class InputState(TypedDict):
    raw_text: str


class OutputState(TypedDict):
    summary: str
    word_count: int


class PipelineState(InputState, OutputState):
    cleaned_text: str
    keywords: list[str]


def normalize_text(state: PipelineState) -> dict[str, str]:
    cleaned = " ".join(state["raw_text"].strip().lower().split())
    return {"cleaned_text": cleaned}


def extract_metrics(state: PipelineState) -> dict[str, object]:
    words = state["cleaned_text"].split()
    unique_long = sorted({w.strip(".,!?") for w in words if len(w.strip(".,!?")) >= 5})
    return {"word_count": len(words), "keywords": unique_long[:5]}


def build_summary(state: PipelineState) -> dict[str, str]:
    kw = ", ".join(state["keywords"]) if state["keywords"] else "none"
    return {"summary": f"{state['word_count']} words | keywords: {kw}"}


builder = StateGraph(
    PipelineState,
    input_schema=InputState,
    output_schema=OutputState,
)
builder.add_sequence([
    ("normalize_text", normalize_text),
    ("extract_metrics", extract_metrics),
    ("build_summary", build_summary),
])
builder.add_edge(START, "normalize_text")
builder.add_edge("build_summary", END)

graph = builder.compile()
result = graph.invoke({"raw_text": "  LangGraph   builds stateful sequential workflows cleanly! "})
```

---

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in the audit environment; run `python code/01_sequential_workflows.py` in an environment with `langgraph>=1.0.0` to observe live output).

```text
=== Sequential Workflow (add_sequence + input/output schemas) ===
Final output: {'summary': '6 words | keywords: builds, cleanly, langgraph, sequential, stateful', 'word_count': 6}

=== Step-by-Step Stream (stream_mode='updates') ===
  [normalize_text] -> {'cleaned_text': 'langgraph builds stateful sequential workflows cleanly!'}
  [extract_metrics] -> {'word_count': 6, 'keywords': ['builds', 'cleanly', 'langgraph', 'sequential', 'stateful']}
  [build_summary] -> {'summary': '6 words | keywords: builds, cleanly, langgraph, sequential, stateful'}
```

Notice that `cleaned_text` and `keywords` appear in the internal update stream, while `invoke()` returns **only** `summary` and `word_count` because of `output_schema`.

---

## 12. Real-World Applications

- **Document ingestion & ETL:** `parse -> scrub_pii -> chunk -> enrich_metadata -> index`.
- **Prompt chaining for content generation:** `outline -> draft -> fact_check_format -> polish_tone`.
- **Support ticket preprocessing:** `normalize_encoding -> detect_language -> redact_secrets -> summarize`.
- **Structured report generation:** `collect_records -> compute_kpis -> render_markdown -> attach_metadata`.
- **Compliance & policy pipelines:** `extract_claims -> check_formatting -> append_disclaimers -> sign_off`.

---

## 13. Advantages & Limitations

### Advantages
- **Maximum predictability:** Exact execution order and bounded cost (always *N* steps).
- **Simple testing & debugging:** Every node can be unit-tested as a plain Python function taking a dict.
- **Zero race conditions:** Only one node executes per superstep, so plain `LastValue` state keys never conflict.
- **Clean checkpointing boundaries:** Resumable step-by-step execution when paired with a checkpointer.

### Limitations
- **No dynamic branching:** Cannot skip irrelevant steps or take alternate paths (see [02-conditional-workflows](../02-conditional-workflows/README.md)).
- **No concurrency:** Independent steps wait in line, increasing total latency (see [04-parallel-execution](../04-parallel-execution/README.md)).
- **No iterative refinement:** Cannot retry or loop until a quality threshold is met (see [06-loops-and-cycles](../06-loops-and-cycles/README.md)).

---

## 14. Common Mistakes & Troubleshooting

1. **Forgetting `START` or `END` edges:**
   - Calling `add_sequence([a, b, c])` registers and connects `a -> b -> c`, but does **not** automatically wire `START -> a` or `c -> END`. Always connect both boundaries explicitly.
2. **Returning the wrong key name (silent typo):**
   - With `TypedDict`, Python does not reject `return {"word_cnt": 5}` at runtime. Downstream nodes read stale or missing `word_count`. Add unit assertions on returned keys or use Pydantic state if strict runtime validation is required.
3. **Mutating input state in place:**
   - Calling `state["items"].append(x)` mutates the existing object reference directly. Return a fresh list (`{"items": state["items"] + [x]}`) or attach a reducer (`Annotated[list[str], operator.add]`).
4. **Assuming `output_schema` removes keys from internal nodes:**
   - `output_schema` only filters the final output returned to the caller. Intermediate nodes still see the full `state_schema`.
5. **Passing `set_entry_point` / `set_finish_point` unnecessarily:**
   - These legacy helpers still exist in some older tutorials, but `add_edge(START, "node")` and `add_edge("node", END)` are the canonical v1.0 style and work uniformly with conditional and parallel edges.

---

## 15. Best Practices

- **Keep nodes cohesive and pure where possible:** Isolate I/O and LLM calls so business transformations can be tested offline.
- **Always define explicit `input_schema` and `output_schema`** for public-facing graphs so internal scratchpad fields never leak to callers.
- **Use `add_edge(START, ...)` and `add_edge(..., END)`** consistently rather than mixing legacy entry/finish helpers.
- **Track lightweight audit metadata** (e.g., `steps_executed: Annotated[list[str], operator.add]`) when debugging multi-stage pipelines.
- **Type-annotate node return dicts** accurately (`dict[str, str]`, etc.) so static checkers catch schema mismatches early.
- **Prefer `stream(stream_mode="updates")`** during development to inspect exactly what each step writes.

---

## 16. Comparison with Related Concepts

| Pattern | Execution Order | Branching | Parallelism | Best Used When |
| :--- | :--- | :--- | :--- | :--- |
| **Sequential Workflow** | Fixed linear order | No | No | Every input needs the exact same ordered steps |
| **Conditional Workflow** | Fixed entry, branched path | Yes | No | Steps depend on runtime input/state checks |
| **Parallel Execution** | Simultaneous fan-out | Optional | Yes | Independent checks/tasks can run concurrently |
| **Loops & Cycles** | Iterative re-execution | Yes | Optional | Output must be refined until a criterion passes |
| **LCEL Pipe (`\|`)** | Linear runnable chain | Limited | Via `RunnableParallel` | Stateless transformations without graph checkpoints/cycles |

**LangGraph sequential workflow vs LCEL chain (`a | b | c`):** Use LCEL for lightweight, stateless prompt-model-parser chains. Use LangGraph `StateGraph` when you need typed shared state across many steps, checkpointing/persistence, streaming node updates, human-in-the-loop interrupts, or a clean path to add branching and loops later.

---

## 17. Key Takeaways

- A sequential workflow in LangGraph is a linear DAG connecting `START -> n1 -> n2 -> ... -> END`.
- Each node runs in its own superstep, receives the latest state snapshot, and returns a **partial dict** of updates.
- `add_sequence([...])` reduces boilerplate for strictly linear node chains, but you still wire `START` and `END`.
- `input_schema` and `output_schema` decouple the caller's contract from internal scratchpad fields.
- Sequential graphs are the right starting point: build cleanly, test offline, then layer in conditionals, parallelism, or cycles only where needed.

---

## 18. Interview Questions & Answers

**Q1. What happens when a node in a sequential `StateGraph` returns `{"summary": "done"}` without returning the other keys in `TypedDict`?**  
LangGraph treats node return values as *partial updates*. Only the `summary` channel is updated; all other channels retain their existing values from previous supersteps.

**Q2. What is the difference between `state_schema`, `input_schema`, and `output_schema` in `StateGraph(...)`?**  
`state_schema` defines all channels available to nodes during execution. `input_schema` restricts the keys accepted from the caller at invocation time, and `output_schema` filters the keys returned to the caller after `END`. This lets graphs hold private scratchpad state without leaking it externally.

**Q3. Does `builder.add_sequence([a, b, c])` create a complete runnable graph by itself?**  
No. `add_sequence` registers the nodes and creates the internal edges `a -> b` and `b -> c`, but you must still connect `START` to the first node and the last node to `END` (or connect them to other nodes in a larger graph).

**Q4. Why might a team choose a LangGraph sequential `StateGraph` over a simple Python function or LCEL pipe?**  
Because `StateGraph` provides named superstep boundaries with built-in checkpointing, durable resume on failure, per-node update streaming (`stream_mode="updates"`), graph visualization, and seamless evolution into branching, cyclic, or human-in-the-loop workflows.

**Q5. What is the risk of mutating a list or dict inside a node instead of returning a new value?**  
In-place mutation bypasses LangGraph's channel update tracking, breaks assumptions about immutable step snapshots, can corrupt replay/time-travel state, and causes subtle bugs when reducers or parallel branches are added later.

**Q6. In LangGraph v1.0, what are the preferred kwargs for separating input and output schemas on `StateGraph`?**  
`input_schema=...` and `output_schema=...` (replacing the older `input=...` and `output=...` parameter names).

---

## 19. Official Documentation & References

- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

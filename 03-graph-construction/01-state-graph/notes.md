# Notes — 01: `StateGraph`

> **Module:** 03 — Graph Construction · **LangGraph Target:** `>=1.0.0`
>
> This guide covers the `StateGraph` builder API from core mental model to internal compilation, schema boundaries, fluent chaining vs. explicit configuration, factory patterns, and production troubleshooting.

---

## 1. Introduction

Every workflow in LangGraph's Graph API starts with a single builder class: **`StateGraph`**. Whether you are assembling a two-step deterministic pipeline or a multi-agent orchestration layer with human-in-the-loop checkpoints, you first declare *what* the graph's state looks like, register *what work* each node performs, wire *how control flows* between nodes, and finally call `.compile()` to turn that blueprint into a runnable, validated execution engine.

Understanding `StateGraph` deeply prevents the most common beginner mistakes—like mutating state in place, confusing construction-time configuration with runtime configuration, or leaking internal scratch fields to external callers.

---

## 2. What is the Concept?

**`StateGraph`** is a stateful, directed-graph **builder** parameterized by a state schema (`TypedDict`, `dataclass`, or Pydantic `BaseModel`).

It follows the classic **Builder Pattern**:
1. **Construction Phase (`StateGraph`):** A mutable specification object where you register schemas, nodes, and edges. Calling `.add_node(...)` or `.add_edge(...)` returns `self`, allowing fluent chaining or line-by-line assembly.
2. **Compilation Phase (`.compile()`):** Validates the graph structure, resolves reducers and channel bindings, attaches optional persistence (`checkpointer`, `store`, `cache`), and freezes the topology into an immutable **`CompiledStateGraph`**.
3. **Execution Phase (`CompiledStateGraph`):** Exposes `invoke`, `ainvoke`, `batch`, `abatch`, `stream`, `astream`, and `get_graph`.

---

## 3. Why It Is Important

- **Explicit Data Contracts:** Registering a state schema up front forces clarity on every channel flowing between steps.
- **Validation Before Runtime:** Calling `.compile()` catches typos in edge targets, missing entry points, and duplicate node names *before* your app hits production traffic or spends LLM tokens.
- **Separation of Concerns:** Construction code (topology, policies, schema wiring) stays cleanly decoupled from execution code (inputs, `RunnableConfig`, runtime `context`, thread IDs).
- **Composable Scaling:** A compiled `StateGraph` satisfies the same runnable interface as a node, meaning any graph can be embedded inside a larger parent graph as a subgraph.
- **Testability via Factories:** Wrapping `StateGraph` construction inside a factory function lets unit tests swap stubs, reducers, checkpointers, or parameters cleanly.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`StateGraph`** | Mutable builder class representing the graph blueprint before compilation. |
| **`CompiledStateGraph`** | Immutable, executable Pregel runtime object returned by `StateGraph.compile()`. |
| **State Schema (`state_schema`)** | The internal schema shared across all nodes (typically a `TypedDict` with optional `Annotated` reducers). |
| **Input / Output Schema** | Optional narrower schemas (`input_schema`, `output_schema`) that restrict what callers send in and receive back. |
| **Context Schema (`context_schema`)** | Optional schema for immutable per-run dependencies (DB handles, API clients, feature flags) accessed via `Runtime[Ctx]`. |
| **Node** | A named Python callable (sync or async) or LangChain `Runnable` that receives state and returns a partial update dict (or `Command`). |
| **`START` / `END`** | Special virtual sentinel nodes exported from `langgraph.graph` marking entry and termination points. |
| **Edge** | Directed transition connecting one (or more) source nodes to a destination node. |
| **Fluent Chaining** | Calling `.add_node(...).add_edge(...).compile()` in a single expression because builder methods return `self`. |
| **Graph Factory** | A function that accepts configuration arguments and returns a fresh `CompiledStateGraph`. |

---

## 5. How It Works Internally

When you instantiate `StateGraph(BuilderState)`, LangGraph does **not** immediately build an execution engine. Instead, it populates internal metadata dictionaries:

1. **Schema Registration & Channel Creation:**
   - LangGraph inspects annotations on `state_schema` (and optional `input_schema` / `output_schema` / `context_schema`).
   - Each field without a reducer maps to a `LastValue` channel (last write wins; concurrent writes raise `InvalidUpdateError`).
   - Each field annotated with a reducer (e.g., `Annotated[list[str], operator.add]`) maps to a `BinaryOperatorAggregate` channel that merges updates atomically at the end of every super-step.
2. **Node Registration (`add_node`):**
   - Stores a `StateNodeSpec` pairing the runnable action with metadata (`retry_policy`, `cache_policy`, `defer`, `destinations`, `input_schema`, `metadata`).
   - Rejects reserved names (`START`, `END`, `__start__`, `__end__`) and duplicate registrations.
3. **Edge & Branch Registration:**
   - Stores normal edges, waiting/barrier edges (`tuple[str, ...] -> str`), and conditional branch definitions.
4. **Compilation (`.compile()`):**
   - Calls internal `validate()` to verify entry connectivity, edge source/target existence, and structural soundness.
   - Translates the declarative blueprint into a **Pregel** graph composed of `PregelNode` readers/writers wired to state channels.
   - Attaches optional `checkpointer`, `store`, `cache`, `interrupt_before`, `interrupt_after`, and `name`.

---

## 6. Architecture & Execution Flow

The diagram below traces the lifecycle from blueprint declaration to a compiled, executable graph.

```mermaid
flowchart LR
    subgraph Construction["1. Construction Phase (Mutable StateGraph)"]
        S["Define Schemas\n(state / input / output / context)"] --> B["StateGraph(BuilderState)"]
        B --> N["add_node(...)\nRegister callables & policies"]
        N --> E["add_edge / add_sequence /\nadd_conditional_edges"]
    end

    subgraph Compilation["2. Compilation Phase"]
        E --> V["compile()\nValidate nodes, edges & channels"]
    end

    subgraph Runtime["3. Execution Phase (CompiledStateGraph)"]
        V --> R["START -> add_five -> multiply_three -> END"]
        R --> OUT["Final State / Stream Events"]
    end

    classDef phase fill:#eef2ff,stroke:#4f46e5,stroke-width:1.5px,color:#1e1b4b
    classDef compile fill:#fff7ed,stroke:#ea580c,stroke-width:2px,color:#7c2d12
    class V compile
```

---

## 7. Important APIs, Classes, Methods & Parameters

### `StateGraph.__init__`

```python
StateGraph(
    state_schema: type[StateT],
    *,
    context_schema: type[ContextT] | None = None,
    input_schema: type[InputT] | None = None,
    output_schema: type[OutputT] | None = None,
)
```

- `state_schema`: Primary internal state type shared across nodes.
- `context_schema` *(replaces deprecated `config_schema` in `>=1.0.0`)*: Schema for immutable runtime dependencies passed via `invoke(input, context=...)` and read inside nodes via `runtime: Runtime[ContextT]`.
- `input_schema`: Restricts allowed keys accepted when invoking the graph.
- `output_schema`: Filters returned state to only public output keys.

### `StateGraph.add_node`

```python
builder.add_node(
    node: str | StateNode,
    action: StateNode | None = None,
    *,
    defer: bool = False,
    metadata: dict[str, Any] | None = None,
    input_schema: type[Any] | None = None,
    retry_policy: RetryPolicy | Sequence[RetryPolicy] | None = None,
    cache_policy: CachePolicy | None = None,
    destinations: dict[str, str] | tuple[str, ...] | None = None,
) -> StateGraph
```

- If `action` is omitted, `node` must be a callable and its `__name__` becomes the node name.
- `retry_policy`: `RetryPolicy(max_attempts=3, ...)` from `langgraph.types`.
- `cache_policy`: `CachePolicy(ttl=60)` from `langgraph.types` (requires `cache=` passed to `.compile()`).
- `defer=True`: Delays execution until all other pending nodes in the graph have completed.
- `destinations`: Declares possible targets when a node returns `Command(goto=...)`, enabling accurate visualization.

### `StateGraph.add_edge`, `add_sequence`, `add_conditional_edges`

- `add_edge(start_key: str | list[str], end_key: str) -> StateGraph`
- `add_sequence(nodes: Sequence[StateNode | tuple[str, StateNode]]) -> StateGraph`
- `add_conditional_edges(source: str, path: Callable, path_map: dict[Any, str] | list[str] | None = None) -> StateGraph`

### `StateGraph.compile`

```python
builder.compile(
    checkpointer: BaseCheckpointSaver | bool | None = None,
    *,
    cache: BaseCache | None = None,
    store: BaseStore | None = None,
    interrupt_before: All | list[str] | None = None,
    interrupt_after: All | list[str] | None = None,
    debug: bool = False,
    name: str | None = None,
) -> CompiledStateGraph
```

---

## 8. Syntax & Code Explanations

### Fluent Method Chaining vs. Explicit Statement-per-Line

In [01_state_graph_builder.py](./code/01_state_graph_builder.py):

```python
return (
    StateGraph(BuilderState)
    .add_node("add_five", add_five)
    .add_node("multiply_three", multiply_three)
    .add_edge(START, "add_five")
    .add_edge("add_five", "multiply_three")
    .add_edge("multiply_three", END)
    .compile()
)
```

- **Why parentheses?** Python requires outer `(...)` to break fluent method calls across multiple lines without ugly trailing backslashes (`\`).
- **Why partial returns?** `def add_five(state: BuilderState) -> dict[str, int]: return {"value": state["value"] + 5}` returns a delta dictionary rather than mutating `state["value"] += 5`. LangGraph merges this delta through the channel's update semantics.
- **When to switch styles?** Use chaining for small, straight-line graphs (< 5 nodes). Switch to `builder = StateGraph(...)` statements when adding loops, conditional routers, comments, or dynamic node registration in loops.

---

## 9. Step-by-Step Implementation

1. **Define the schema** with `TypedDict` (or Pydantic/dataclass when validation matters).
2. **Write focused node functions** taking `state` and returning only the keys they modify.
3. **Instantiate `StateGraph(Schema)`** with optional `input_schema`, `output_schema`, or `context_schema`.
4. **Register nodes** with clear, verb-based names (`"fetch_docs"`, `"score_draft"`, `"add_five"`).
5. **Wire edges** starting from `START` and terminating at `END`.
6. **Call `.compile()`** once at module or factory time (never inside a tight request loop unless parameters change).
7. **Execute** via `.invoke()`, `.ainvoke()`, `.stream()`, or `.batch()`.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

### Example A — Fluent Builder (from repo code)

See [01_state_graph_builder.py](./code/01_state_graph_builder.py).

### Example B — Graph Factory with Separate Input/Output & Context Schemas

```python
from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import RetryPolicy


class InputState(TypedDict):
    raw_text: str


class OutputState(TypedDict):
    result: str
    passed: bool


class InternalState(InputState, OutputState):
    word_count: int


class AppContext(TypedDict):
    min_words: int


def normalize(state: InputState) -> dict[str, object]:
    cleaned = " ".join(state["raw_text"].strip().split())
    return {"word_count": len(cleaned.split()), "result": cleaned}


def evaluate(state: InternalState, runtime: Runtime[AppContext]) -> dict[str, bool]:
    return {"passed": state["word_count"] >= runtime.context["min_words"]}


def make_checker_graph(name: str = "text_checker") -> CompiledStateGraph:
    builder = StateGraph(
        state_schema=InternalState,
        input_schema=InputState,
        output_schema=OutputState,
        context_schema=AppContext,
    )
    builder.add_node("normalize", normalize, retry_policy=RetryPolicy(max_attempts=2))
    builder.add_node("evaluate", evaluate)
    builder.add_edge(START, "normalize")
    builder.add_edge("normalize", "evaluate")
    builder.add_edge("evaluate", END)
    return builder.compile(name=name)
```

---

## 11. Expected Output

> **Note:** Outputs below are **illustrative** because `langgraph` is not preinstalled in this static audit environment. Run the script locally with `langgraph>=1.0.0` to observe live execution.

Running `python 03-graph-construction/01-state-graph/code/01_state_graph_builder.py`:

```text
{'value': 21}
```

Trace for `{"value": 2}`:
- Initial input: `{"value": 2}`
- After `add_five`: `{"value": 7}`
- After `multiply_three`: `{"value": 21}`
- Reaches `END` and returns `{'value': 21}`.

For Example B with `app.invoke({"raw_text": "  hello   langgraph world "}, context={"min_words": 3})`:

```text
{'result': 'hello langgraph world', 'passed': True}
```

Notice that internal key `word_count` is **not** present in the returned dict because `output_schema=OutputState` filters the output.

---

## 12. Real-World Applications

- **Document Ingestion Pipelines:** Strict `InputState` (`file_path`) → internal OCR/chunking scratchpad → clean `OutputState` (`doc_id`, `chunk_count`).
- **Multi-Tenant Agent Factories:** Constructing tenant-specific compiled graphs with per-tenant `context_schema` dependencies and optional checkpointers.
- **Configurable Evaluation Harnesses:** Wrapping graph builders in factories to swap mock LLM nodes in unit tests against real model nodes in integration tests.
- **Policy-Protected Tool Nodes:** Attaching `RetryPolicy` directly to network-calling nodes without cluttering business logic with `try/except` loops.

---

## 13. Advantages & Limitations

**Advantages**
- Clear separation between graph specification and compiled runtime execution.
- Compile-time checks prevent dangling edges and invalid node names early.
- Flexible coding style: fluent chaining for concise prototypes, explicit statements for large systems.
- Rich node-level policies (`retry_policy`, `cache_policy`, `defer`) built directly into `add_node()`.

**Limitations**
- `StateGraph` is mutable and **not thread-safe** during construction—build graphs at startup or inside factories, then share the immutable `CompiledStateGraph`.
- Changing topology after `.compile()` requires constructing and compiling a new graph instance.
- Heavy Pydantic schema validation on every state transition adds small CPU overhead compared to lightweight `TypedDict` schemas.

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom / Error | Fix |
| :--- | :--- | :--- |
| Forgetting `.compile()` | `AttributeError: 'StateGraph' object has no attribute 'invoke'` | Always end builder construction with `.compile()`. |
| Missing `START` edge | `ValueError: Graph must have an entrypoint: add at least one edge from START to another node` | Add `builder.add_edge(START, "first_node")`. |
| Typo in edge node name | `ValueError: Found edge starting/ending at unknown node '...'` | Match strings passed to `add_node` and `add_edge` exactly. |
| Mutating `state` in place | Subtle state corruption or missing update diffs in streaming | Return a new partial dict (`{"value": state["value"] + 5}`). |
| Using deprecated `config_schema` | Deprecation warning / mismatch with `Runtime` | Use `context_schema` and pass `context=...` at invoke time. |
| Re-compiling inside a hot request loop | Unnecessary CPU overhead and lost graph-level caches | Compile once at app startup (or memoize factory output). |

---

## 15. Best Practices

1. **Compile once, invoke many times:** Treat `CompiledStateGraph` as a reusable service object.
2. **Use `START` and `END` explicitly:** Avoid legacy `set_entry_point()` / `set_finish_point()`.
3. **Keep node names semantic and stable:** Node names appear in checkpoints, traces, and Mermaid diagrams—renaming them breaks resume compatibility for in-flight threads.
4. **Use graph factories for parameterization:** Never store mutable per-request state in module globals referenced by nodes.
5. **Enforce `input_schema` and `output_schema` at API boundaries:** Prevent internal scratch state from coupling callers to implementation details.
6. **Type-hint node return values:** Annotate `-> dict[str, int]` (or `Command[Literal[...]]`) so linters catch mismatched keys early.

---

## 16. Comparison with Related Concepts

| Aspect | `StateGraph` (Graph API) | Functional API (`@entrypoint` / `@task`) | `MessageGraph` (Deprecated) |
| :--- | :--- | :--- | :--- |
| **Mental Model** | Declarative nodes, edges & shared state schema | Imperative Python control flow (`if`, `for`, `async`) | List of chat messages only |
| **Visualization** | First-class (`get_graph()`, Mermaid, PNG, ASCII) | Limited compared to explicit graph topologies | Same as `StateGraph` |
| **Best For** | Complex topologies, multi-agent teams, clear diagrams, team collaboration | Straightforward sequential/looping logic in plain Python | *Do not use in new code*—use `StateGraph(MessagesState)` |
| **Schema Control** | Explicit `state`, `input`, `output`, `context` schemas | Python function signatures | Hardcoded message list |

---

## 17. Key Takeaways

- `StateGraph` is a **mutable builder**; `.compile()` validates and freezes it into an immutable **`CompiledStateGraph`**.
- Use **fluent chaining** for concise small graphs and **explicit `builder = ...` statements** for complex production graphs.
- Return **partial state update dicts** from nodes rather than mutating incoming `state`.
- Prefer `context_schema` + `Runtime` (LangGraph `>=1.0.0`) over deprecated `config_schema` for immutable dependencies.
- Wrap construction inside **factory functions** to cleanly configure tests, retries, checkpointers, and parameters.

---

## 18. Interview Questions & Answers

**Q1. What is the difference between `StateGraph` and `CompiledStateGraph`?**
> `StateGraph` is the mutable builder used to declare schemas, nodes, and edges. Calling `.compile()` validates topology integrity, binds state channels/reducers, attaches optional checkpointers/stores/caches, and returns an immutable `CompiledStateGraph` that actually executes via Pregel (`invoke`, `stream`, `batch`).

**Q2. What checks does `.compile()` perform automatically?**
> It checks that the graph has an entry edge from `START`, that every edge references registered nodes (or `START`/`END`), that node names are unique and not reserved, and that channels/reducers are validly configured. It fails fast before any node executes.

**Q3. Why should you prefer `input_schema` and `output_schema` alongside `state_schema`?**
> Production graphs often need internal scratch fields (retry counters, raw API payloads, intermediate tokens). Separating `input_schema` and `output_schema` prevents callers from accidentally setting internal fields and prevents internal implementation details from leaking into API responses.

**Q4. In LangGraph `>=1.0.0`, how do you pass immutable dependencies like a database client into nodes?**
> Declare a `context_schema` on `StateGraph(..., context_schema=MyContext)`, pass `context={...}` when calling `invoke()`/`stream()`, and accept `runtime: Runtime[MyContext]` as a node parameter to read `runtime.context`. This replaces the older `config_schema` pattern.

**Q5. Why does `StateGraph` support fluent method chaining, and when should you avoid it?**
> Every mutating builder method (`add_node`, `add_edge`, `add_sequence`, `add_conditional_edges`) returns `self` so small pipelines read concisely top-to-bottom. Avoid long chains for complex graphs with conditional routing, loops, or inline comments—explicit `builder.<method>(...)` statements are far easier to read, diff, and debug.

**Q6. What is the Graph Factory Pattern, and why is it valuable in production?**
> A factory function accepts configuration (model client, retry settings, multiplier, checkpointer) and returns a freshly compiled `CompiledStateGraph`. It eliminates global mutable state, simplifies unit testing with fake dependencies, and lets you instantiate distinct graph variants cleanly.

---

## 19. Official Documentation & References

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Overview](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

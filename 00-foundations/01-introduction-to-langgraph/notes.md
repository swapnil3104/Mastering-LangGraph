# Notes — Introduction to LangGraph

> Comprehensive study and interview-prep companion for `01-introduction-to-langgraph`. This guide synthesizes the mental model, internals, APIs, and code walkthrough while cross-linking to the five preserved deep-dive guides in this folder so nothing is duplicated verbatim.

---

## 1. Introduction

Modern LLM applications rarely stop at a single prompt and response. Real assistants call tools, recover from invalid JSON, inspect intermediate outputs, pause for human approval, and remember multi-turn context across requests. **LangGraph** provides a low-level, explicit, stateful orchestration runtime built specifically for those workflows.

To dive deeper into individual subtopics as you study, keep these guides open alongside these notes:
- [what-is-langgraph.md](./what-is-langgraph.md) — Formal definition and introductory examples
- [why-langgraph.md](./why-langgraph.md) — Failure modes of naive chains and black-box agents
- [langgraph-vs-langchain.md](./langgraph-vs-langchain.md) — Side-by-side comparison and migration criteria
- [core-concepts.md](./core-concepts.md) — Deep dive into the 8 core primitives
- [architecture-overview.md](./architecture-overview.md) — Pregel super-steps, channels, and checkpoint storage

---

## 2. What Is the Concept?

**LangGraph** is an open-source framework and execution runtime (from the LangChain ecosystem) for modeling AI workflows and agents as **stateful directed graphs**. Unlike linear pipelines (which run step A → B → C once), a LangGraph application can:

- Maintain a **typed, shared state schema** across every step.
- **Branch conditionally** based on LLM outputs, validation scores, or business rules.
- **Loop cyclically** (for retries, tool-calling loops, or critique-and-revise cycles) with safety bounds.
- **Persist state automatically** at step boundaries for multi-turn memory, fault recovery, and time-travel debugging.
- **Pause and resume** execution cleanly for human-in-the-loop (HITL) approvals.

See [what-is-langgraph.md](./what-is-langgraph.md) for the mathematical state-transition view and a draft-reviewer mini-project.

---

## 3. Why It Is Important

Linear chains excel at fixed transformations, while completely opaque agent wrappers sacrifice predictability. Production AI systems sit right in the middle: they need **reliable guardrails around flexible reasoning**.

| Production Requirement | Why Naive Chains Struggle | How LangGraph Addresses It |
| :--- | :--- | :--- |
| Iterative refinement / tool loops | Directed acyclic graphs (DAGs) forbid cycles | Native cyclic edges bounded by `recursion_limit` |
| Failure recovery & crash safety | Progress lost if step 4 of 5 throws | Per-step checkpointing via checkpointers |
| Explicit control flow | Hidden prompt loops are hard to audit | Visible graph topology exported via Mermaid/ASCII |
| Multi-turn conversational state | Manual database serialization boilerplate | Built-in `thread_id` scoped state snapshots |
| Human approval before risky actions | Blocking HTTP threads wastes resources | Non-blocking `interrupt()` + `Command(resume=...)` |

Full breakdown of the five failure modes of naive chains lives in [why-langgraph.md](./why-langgraph.md).

---

## 4. Core Concepts & Terminology

| Primitive | Role | Key Rule |
| :--- | :--- | :--- |
| **State** | Typed snapshot (`TypedDict`, dataclass, or Pydantic `BaseModel`) shared across the graph | Treat incoming state as read-only; model fields explicitly |
| **Node** | Sync or async Python function receiving state (and optional runtime/config) | Return a **partial dict** containing only keys you updated |
| **Edge** | Directed transition (`START`, static, or conditional) | Controls which node(s) execute in the next super-step |
| **Reducer** | Merge function bound via `Annotated[type, fn]` (e.g., `operator.add`, `add_messages`) | Prevents parallel or sequential updates from clobbering history |
| **MessagesState** | Built-in convenience state with `messages: Annotated[list[AnyMessage], add_messages]` | Standard baseline for chat and tool-calling graphs |
| **Command** | Modern return object combining state `update` and routing `goto` | Simplifies dynamic handoffs and HITL resumes |
| **Checkpointer** | Persistence adapter (e.g., `InMemorySaver`, SQLite, Postgres) | Saves state snapshots per `thread_id` after super-steps |
| **Super-step** | Discrete synchronous execution round in the Pregel-inspired loop | All active nodes in a round read the same snapshot |

See [core-concepts.md](./core-concepts.md) for `Send`, `interrupt()`, streaming modes, and reducer commutativity formulas.

---

## 5. How It Works Internally

When you call `builder.compile()`, LangGraph validates the graph structure (checking for unreachable nodes, missing targets, or invalid channel definitions) and compiles it into an executable **Pregel runtime** object (`CompiledStateGraph`).

During `invoke()` or `stream()`, execution proceeds in **Bulk Synchronous Parallel (BSP) super-steps**:

1. **Plan:** Determine the active nodes scheduled for super-step $t$ from updated channels (starting with nodes attached to `START`).
2. **Execute:** Run active nodes using the consistent snapshot $s_t$. Independent nodes scheduled in the same super-step can execute in parallel.
3. **Update:** Apply each node's returned partial dictionary through the corresponding channel **reducer** (default: last-write-wins overwrite; with reducer: merge function).
4. **Checkpoint (optional):** Persist snapshot $s_{t+1}$ to the configured checkpointer under `thread_id`.
5. **Repeat / Halt:** Continue to super-step $t + 1$ until no nodes are scheduled (`END` reached) or $t$ reaches `recursion_limit` (default `25`).

Dive deeper into channels, durability modes, and time-travel state forking in [architecture-overview.md](./architecture-overview.md).

---

## 6. Architecture & Execution Flow

The diagram below shows both the **conceptual architecture** and the exact execution flow of [`code/01_langgraph_introduction.py`](./code/01_langgraph_introduction.py):

```mermaid
flowchart TD
    IN["Input: {topic: 'LangGraph', summary: '', steps: 0}"] --> S(["START"])
    S -->|"Super-step 1"| N1["define_problem\n(updates: summary, steps=1)"]
    N1 -->|"Channel merge"| C1["State Snapshot s1"]
    C1 -->|"Super-step 2"| N2["highlight_capability\n(updates: summary, steps=2)"]
    N2 -->|"Channel merge"| C2["State Snapshot s2"]
    C2 --> E(["END"])
    E --> OUT["Final Output State"]
```

Notice how each node reads the latest committed snapshot and writes back **only a partial update**, allowing LangGraph to track diffs, persist checkpoints, and stream granular updates cleanly.

---

## 7. Important APIs, Classes, Methods & Parameters

| Symbol | Import Path (`langgraph>=1.0.0`) | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `StateGraph` | `from langgraph.graph import StateGraph` | Graph builder. Signature: `StateGraph(state_schema, input_schema=None, output_schema=None, context_schema=None)` |
| `START`, `END` | `from langgraph.graph import START, END` | Virtual entry and exit sentinel node names |
| `MessagesState` | `from langgraph.graph import MessagesState` | Prebuilt `TypedDict` state with `add_messages` reducer |
| `builder.add_node(name, fn)` | Method on `StateGraph` | Registers a sync/async node callable |
| `builder.add_edge(src, dst)` | Method on `StateGraph` | Connects two nodes (or `START` / `END`) unconditionally |
| `builder.add_conditional_edges(src, fn, path_map=...)` | Method on `StateGraph` | Routes dynamically based on state; `path_map` keeps Mermaid diagrams accurate |
| `builder.compile(checkpointer=..., store=...)` | Method on `StateGraph` | Validates and returns a `CompiledStateGraph` |
| `app.invoke(input, config=...)` | Method on compiled graph | Runs graph to completion and returns final state |
| `app.stream(input, config=..., stream_mode=...)` | Method on compiled graph | Streams `"values"`, `"updates"`, `"messages"`, or `"custom"` events |
| `app.get_graph().draw_mermaid()` | Inspection helper | Exports Mermaid syntax for documentation and debugging |
| `InMemorySaver` | `from langgraph.checkpoint.memory import InMemorySaver` | Dev/test in-memory checkpointer keyed by `thread_id` |

> **v1.0 API Note:** Pass runtime context via `context_schema=...` instead of deprecated `config_schema`, and prefer `StateGraph(MessagesState)` over deprecated `MessageGraph`.

---

## 8. Syntax & Code Explanations

Key excerpts from [`code/01_langgraph_introduction.py`](./code/01_langgraph_introduction.py):

```python
class IntroState(TypedDict):
    topic: str
    summary: str
    steps: int
```

- Using `TypedDict` gives lightweight runtime dictionaries plus static type checking for every node.
- No custom reducer is attached here, so each key uses LangGraph's default **last-write-wins** channel semantics.

```python
def define_problem(state: IntroState) -> dict[str, Any]:
    topic = state.get("topic", "LangGraph").strip() or "LangGraph"
    current_steps = state.get("steps", 0)
    return {
        "summary": f"{topic} models AI workflows as stateful graphs.",
        "steps": current_steps + 1,
    }
```

- The function takes `state` and returns a partial `dict[str, Any]` containing only the two updated fields (`summary` and `steps`), leaving `topic` untouched.
- Using `.get()` with defensive defaults prevents `KeyError` if a caller omits optional keys.

```python
builder = StateGraph(IntroState)
builder.add_node("define_problem", define_problem)
builder.add_node("highlight_capability", highlight_capability)
builder.add_edge(START, "define_problem")
builder.add_edge("define_problem", "highlight_capability")
builder.add_edge("highlight_capability", END)
return builder.compile()
```

- Construction is declarative; nothing executes until `.invoke()` or `.stream()` is called on the compiled graph.

---

## 9. Step-by-Step Implementation

Follow these steps to recreate the lesson's graph from scratch:

1. **Import primitives:** Import `StateGraph`, `START`, and `END` from `langgraph.graph`.
2. **Design the state schema:** Decide the minimal fields needed across nodes (`topic`, `summary`, `steps`).
3. **Write pure-style node functions:** Each function accepts `state`, computes a transformation, and returns only changed keys.
4. **Wire topology:** Instantiate `StateGraph(IntroState)`, register nodes with `add_node`, and connect transitions from `START` through `END`.
5. **Compile:** Call `builder.compile()` to validate edges and obtain the executable graph.
6. **Invoke with initial state:** Pass `{"topic": "LangGraph", "summary": "", "steps": 0}` to `app.invoke(...)` and inspect the final dictionary.

---

## 10. Practical Examples

### Example A: Running the Lesson Script

```bash
python 00-foundations/01-introduction-to-langgraph/code/01_langgraph_introduction.py
```

### Example B: Adding a Reducer for an Execution Trace (Extension Pattern)

When you want nodes to **append** rather than overwrite history, attach `operator.add` via `Annotated`:

```python
from typing import Annotated, TypedDict
import operator
from langgraph.graph import END, START, StateGraph


class TracedState(TypedDict):
    topic: str
    trace: Annotated[list[str], operator.add]


def step_one(state: TracedState) -> dict:
    return {"trace": [f"framed:{state['topic']}"]}


def step_two(state: TracedState) -> dict:
    return {"trace": ["highlighted:cycles,memory,hitl"]}


builder = StateGraph(TracedState)
builder.add_node("step_one", step_one)
builder.add_node("step_two", step_two)
builder.add_edge(START, "step_one")
builder.add_edge("step_one", "step_two")
builder.add_edge("step_two", END)
app = builder.compile()
print(app.invoke({"topic": "LangGraph", "trace": []}))
```

---

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in the static audit environment where these notes were verified. Run the script in your own Python `>= 3.11` virtual environment with `langgraph>=1.0.0` installed to reproduce live output.

**Illustrative output for `code/01_langgraph_introduction.py`:**

```text
Final state: {'topic': 'LangGraph', 'summary': 'LangGraph models AI workflows as stateful graphs. Supports cycles, memory, and HITL.', 'steps': 2}
```

**Illustrative output for Example B (`TracedState`):**

```text
{'topic': 'LangGraph', 'trace': ['framed:LangGraph', 'highlighted:cycles,memory,hitl']}
```

---

## 12. Real-World Applications

| Domain | Graph Topology | Key LangGraph Primitive Used |
| :--- | :--- | :--- |
| Customer support triage | Classify → Retrieve → Draft → Escalate | Conditional edges + `InMemorySaver`/Postgres |
| Code-generation assistant | Plan → Edit → Test → Fix Loop | Bounded cyclic edges + `recursion_limit` |
| Deep research pipeline | Decompose → Parallel Search → Synthesize | Parallel fan-out super-steps + list reducers |
| Compliance approval workflow | Extract → Validate → Human Sign-off → Archive | `interrupt()` + `Command(resume=...)` |
| Structured extraction | Parse → Validate Schema → Retry on Error | Deterministic node mixed with LLM node |

---

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Explicit, inspectable control flow (Mermaid/ASCII export) | Slightly more setup than a 3-line prompt chain |
| Native support for cycles, branching, and parallelism | Requires schema-first thinking and reducer discipline |
| Built-in checkpointing, streaming, and HITL interrupts | Parallel writes without reducers trigger `InvalidUpdateError` |
| Gradual adoption: mix pure Python nodes with LLM calls | Easy to over-engineer simple single-call linear tasks |

---

## 14. Common Mistakes & Troubleshooting

| Symptom / Mistake | Root Cause | Fix |
| :--- | :--- | :--- |
| Node returns mutated `state` directly | Modifying input dict in place breaks diff semantics | Return a new dict containing **only updated keys** |
| History list contains only the last item | Missing reducer on a list field (defaults to overwrite) | Annotate field as `Annotated[list[str], operator.add]` or use `add_messages` |
| `InvalidUpdateError` during parallel fan-out | Two active nodes write to the same non-reducer key | Add a commutative reducer or write to distinct keys |
| `GraphRecursionError` | Cyclic edge never reaches `END` within limit | Add a loop counter, exit guard, or raise `recursion_limit` carefully |
| `ValueError: Node ... not found` | Typo in `add_edge` / `path_map` node identifier | Match node name strings exactly across `add_node` and edges |

---

## 15. Best Practices

1. **Keep state minimal and serializable:** Store JSON/msgpack-friendly primitives so checkpointers work cleanly.
2. **Return partial updates:** Only emit keys your node intentionally changed.
3. **Pass `path_map` to `add_conditional_edges`:** Enables accurate static visualization with `draw_mermaid()`.
4. **Always bound loops:** Track attempt counters explicitly in state and keep `recursion_limit` realistic.
5. **Isolate side effects:** Put LLM calls, HTTP requests, and DB writes inside dedicated nodes so unit tests stay fast.

---

## 16. Comparison with Related Concepts

| Dimension | Plain Python Functions | LangChain LCEL | LangGraph `StateGraph` |
| :--- | :--- | :--- | :--- |
| Topology | Imperative code | Directed acyclic graph (DAG) | Stateful cyclic graph |
| Loops & retries | Manual `while` loops | Limited / awkward | First-class cyclic edges |
| Shared state | Manual parameter passing | Dict/object piping | Typed state channels + reducers |
| Checkpointing | Custom DB code | None built in | Native per-step persistence |
| Best fit | Simple scripts | Linear prompt → model → parser | Multi-step agents, HITL, durable flows |

For the full comparison matrix and complexity selection formula, see [langgraph-vs-langchain.md](./langgraph-vs-langchain.md).

---

## 17. Key Takeaways

- LangGraph models AI workflows as **typed, stateful, cyclic directed graphs**.
- Every graph combines **State**, **Nodes** (partial update functions), and **Edges** (static/conditional transitions).
- Execution runs in discrete Pregel-inspired **BSP super-steps** bounded by `recursion_limit` (default `25`).
- Reducers (`operator.add`, `add_messages`) enable safe sequential accumulation and parallel fan-in.
- Start with offline deterministic graphs (`01_langgraph_introduction.py`) to master orchestration mechanics before adding LLMs.

---

## 18. Interview Questions & Answers

**Q1: What exact problem does LangGraph solve that linear LLM chains cannot?**  
A: Linear chains (DAGs) execute in one forward pass without built-in cycles, durable state snapshots, or pause-and-resume control. LangGraph adds first-class cyclic routing, typed state channels with reducers, automatic checkpointing per super-step, and native HITL interrupts.

**Q2: Why should a LangGraph node return a partial dictionary instead of the entire mutated `state`?**  
A: Returning only modified keys prevents accidental overwrites of unrelated fields during concurrent super-steps, keeps reducer semantics explicit, reduces unnecessary writes, and makes streamed `"updates"` diffs clean and debuggable.

**Q3: What is a super-step in LangGraph?**  
A: A super-step is one synchronous round in LangGraph's Pregel-inspired execution loop: all currently active nodes read the same committed snapshot, execute (potentially in parallel), emit partial updates, merge updates through reducers, and optionally write a checkpoint before advancing.

**Q4: How does LangGraph prevent accidental infinite loops?**  
A: By enforcing a `recursion_limit` (default `25`) in the runnable config. If execution reaches the limit without halting at `END`, LangGraph raises `GraphRecursionError`.

**Q5: When would you choose a reducer vs last-write-wins state updates?**  
A: Use default last-write-wins for scalar fields representing the "current value" (like `status`, `retry_count`, or `final_answer`). Use a reducer (`operator.add`, `add_messages`, or a custom function) whenever multiple steps or parallel nodes must accumulate values without overwriting each other.

**Q6: How does `StateGraph` handle `input_schema`, `output_schema`, and `context_schema` in v1.0?**  
A: `StateGraph` accepts optional `input_schema` and `output_schema` to expose narrower public contracts while keeping internal scratchpad keys private, and `context_schema` (replacing deprecated `config_schema`) to type immutable runtime dependencies like database pools or user IDs.

---

## 19. Official Documentation & References

- [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Using the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangChain Academy](https://academy.langchain.com/)
- [Pregel: A System for Large-Scale Graph Processing (Google, 2010)](https://research.google/pubs/pregel-a-system-for-large-scale-graph-processing/)

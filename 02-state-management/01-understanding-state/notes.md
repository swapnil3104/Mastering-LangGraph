# Notes — Understanding State

## 1. Introduction

Every non-trivial agentic workflow needs a reliable way to remember what happened in earlier steps—user inputs, intermediate calculations, tool results, retrieved documents, retry counts, and routing flags. In LangGraph, **state** is the explicit, typed data structure that serves as the **single source of truth** shared across every node in a graph.

Unlike ad-hoc global variables or tangled parameter passing between functions, LangGraph manages state declaratively: you define its shape once, pass it to `StateGraph`, and let the runtime coordinate reads, merges, persistence, and streaming after every execution step.

---

## 2. What Is State in LangGraph?

In LangGraph, **state** is a structured snapshot representing the current knowledge of a workflow at a specific point in execution.

- Every node function receives the current state snapshot as its primary argument (`state`).
- Instead of mutating `state` in place, a node returns a dictionary (or partial update) describing what changed.
- After all active nodes in the current **super-step** complete, LangGraph applies their updates to the state channels to produce the next immutable-feeling snapshot for the subsequent super-step.

---

## 3. Why It Is Important

- **Single Source of Truth:** Every node reads from and writes to one documented contract, eliminating hidden side effects.
- **Persistence & Time Travel:** Because state is updated in discrete snapshots, checkpointers can save state after every super-step, enabling crash recovery, replay, and forking.
- **Human-in-the-Loop (HITL):** Pausing a graph (`interrupt`) and resuming hours later only works because the entire workflow context lives inside serializable state.
- **Observability & Streaming:** You can stream state deltas (`stream_mode="updates"`) or full snapshots (`stream_mode="values"`) directly to a UI or logger.
- **Safe Concurrency:** Modeling state as independent per-key channels lets LangGraph detect conflicting parallel writes deterministically rather than silently corrupting memory.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **State Snapshot** | The dictionary/object containing the values of all state fields at the start of a super-step. |
| **State Schema** | The type definition (`TypedDict`, `dataclass`, or Pydantic `BaseModel`) describing allowed keys, value types, and optional reducers. |
| **Channel** | The internal LangGraph storage primitive backing each individual state key (e.g., `LastValue`, `BinaryOperatorAggregate`). |
| **Super-step** | One discrete tick of LangGraph's Pregel-inspired execution loop where all scheduled nodes run concurrently against the same starting snapshot. |
| **Node Output (Delta)** | The partial dict returned by a node representing updates to one or more channels. |
| **Checkpoint** | A serialized snapshot of all channel values persisted after a super-step finishes. |
| **Serializable State** | State containing only data safely encoded by checkpoint serializers (primitives, dicts, lists, LangChain messages, Pydantic models, dataclasses). |

---

## 5. How It Works Internally

Under the hood, compiling a `StateGraph(Schema)` inspects every field annotation in `Schema` and constructs a dictionary of **channels**:

1. **Unannotated field (`total: float`)** → creates a **`LastValue`** channel. It stores a single value, accepts at most **one** write per super-step, and overwrites the previous value with the new one. If two nodes run in parallel and both write to `total`, LangGraph raises `InvalidUpdateError`.
2. **Annotated field (`logs: Annotated[list[str], operator.add]`)** → creates a **`BinaryOperatorAggregate`** channel. It folds one or more writes within a super-step using the provided binary reducer function `reducer(current, update)`.
3. **Ephemeral/managed fields** → LangGraph also supports internal managed values (e.g., remaining step budgets) and channel transitions between super-steps.

During each super-step:
- Every active node reads a consistent snapshot of the channels **from before the super-step began** (nodes in the same super-step do not see each other's writes yet).
- Returned updates are buffered as channel writes.
- At the barrier at the end of the super-step, each channel applies its queued writes to produce the state for the next super-step, and the checkpointer (if configured) persists that snapshot.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    IN["Caller Input Dict"] --> INIT["Super-step 0: Initialize Channels"]
    INIT --> N1["Node: calculate_total"]
    N1 -->|"delta: {total: 39.0}"| CH1["Channel Layer (LastValue Merge)"]
    CH1 --> S1["Snapshot s_1"]
    S1 --> N2["Node: confirm_order"]
    N2 -->|"delta: {status: 'Confirmed...'}"| CH2["Channel Layer (LastValue Merge)"]
    CH2 --> S2["Snapshot s_2"]
    S2 --> OUT["Final Output Dict"]
```

Notice how `confirm_order` receives the updated `total` produced by `calculate_total`, while `item`, `quantity`, and `unit_price` pass through unchanged across every super-step.

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Location | Purpose |
| :--- | :--- | :--- |
| `StateGraph(state_schema, *, context_schema=None, input_schema=None, output_schema=None)` | `langgraph.graph` | Declares a stateful graph backed by `state_schema`. |
| `START`, `END` | `langgraph.graph` | Virtual entry and exit sentinel nodes. |
| `builder.add_node(name, action)` | `StateGraph` | Registers a Python callable receiving `state` and returning a partial update dict. |
| `builder.add_edge(start_key, end_key)` | `StateGraph` | Connects nodes sequentially or in fan-out/fan-in patterns. |
| `builder.compile(checkpointer=None)` | `StateGraph` | Converts the declarative builder into an executable `CompiledStateGraph`. |
| `app.invoke(input, config=None, context=None)` | `CompiledStateGraph` | Runs the graph to completion and returns the final state snapshot. |
| `app.stream(input, stream_mode="values" \| "updates")` | `CompiledStateGraph` | Yields either full snapshots (`values`) or per-node deltas (`updates`) per super-step. |

> **Current (`>=1.0.0`) API Note:** Runtime read-only dependencies (like DB clients or user IDs) belong in `context_schema` (passed via `context=...`), not inside persistent graph state. `config_schema` is deprecated.

---

## 8. Syntax & Code Explanations

From [code/01_basic_state.py](./code/01_basic_state.py):

```python
class OrderState(TypedDict):
    """Shared state schema representing an order moving through fulfillment."""

    item: str
    quantity: int
    unit_price: float
    total: float
    status: str


def calculate_total(state: OrderState) -> dict[str, Any]:
    return {"total": state["quantity"] * state["unit_price"]}
```

- `OrderState` defines five independent `LastValue` channels.
- `calculate_total` reads `quantity` and `unit_price`, computes `total`, and returns **only** `{"total": ...}`.
- `confirm_order` reads `quantity`, `item`, and the newly computed `total`, returning **only** `{"status": ...}`.

---

## 9. Step-by-Step Implementation

1. **Define the state schema:** List every field that must persist between nodes.
2. **Keep runtime objects out of state:** Pass DB clients, HTTP sessions, and API clients via `context_schema` or closures.
3. **Write pure node functions:** Read from `state`, compute outputs, and return a dict containing only modified keys.
4. **Instantiate `StateGraph(OrderState)`** and register nodes with `add_node`.
5. **Wire edges** starting from `START` and terminating at `END`.
6. **Compile and invoke** with the initial state dictionary.

---

## 10. Practical Example (`langgraph>=1.0.0`)

```python
from typing import Any, TypedDict
from langgraph.graph import END, START, StateGraph


class OrderState(TypedDict):
    item: str
    quantity: int
    unit_price: float
    total: float
    status: str


def calculate_total(state: OrderState) -> dict[str, Any]:
    return {"total": state["quantity"] * state["unit_price"]}


def confirm_order(state: OrderState) -> dict[str, Any]:
    return {
        "status": f"Confirmed {state['quantity']}x {state['item']} for ${state['total']:.2f}"
    }


builder = StateGraph(OrderState)
builder.add_node("calculate_total", calculate_total)
builder.add_node("confirm_order", confirm_order)
builder.add_edge(START, "calculate_total")
builder.add_edge("calculate_total", "confirm_order")
builder.add_edge("confirm_order", END)

app = builder.compile()
result = app.invoke(
    {
        "item": "LangGraph Handbook",
        "quantity": 2,
        "unit_price": 19.5,
        "total": 0.0,
        "status": "new",
    }
)
print(result)
```

---

## 11. Expected Output

> **Illustrative Output** (since `langgraph` is not preinstalled in this audit environment; run locally with `langgraph>=1.0.0` to verify live execution):

```text
{'item': 'LangGraph Handbook', 'quantity': 2, 'unit_price': 19.5, 'total': 39.0, 'status': 'Confirmed 2x LangGraph Handbook for $39.00'}
```

With `stream_mode="updates"`, you would observe:

```text
{'calculate_total': {'total': 39.0}}
{'confirm_order': {'status': 'Confirmed 2x LangGraph Handbook for $39.00'}}
```

---

## 12. Real-World Applications

- **Order & Invoice Processing:** Sequential calculation, tax enrichment, fraud screening, and confirmation.
- **Document Pipelines:** Tracking raw text, extracted entities, summary, and validation status.
- **Customer Support Triage:** Holding ticket text, detected intent, urgency score, and assigned queue.
- **RAG Workflows:** Carrying user query, rewritten queries, retrieved chunks, relevance grades, and final grounded response.

---

## 13. Advantages & Limitations

### Advantages
- Explicit data contract makes large workflows readable and debuggable.
- Natural fit for checkpointing, retries, replay, and streaming.
- Clear decoupling between nodes (nodes communicate strictly via state, not direct calls).

### Limitations
- Storing oversized payloads (raw PDFs, huge DataFrames, base64 blobs) slows checkpoint serialization; store references/URIs instead.
- No automatic locking for concurrent writes to unannotated fields (intentional fail-fast behavior via `InvalidUpdateError`).
- Mutable objects mutated in place bypass channel tracking and can corrupt history snapshots.

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Mutating `state["items"].append(x)` directly | Checkpoint corruption or missing updates in streams | Return a new list/value instead (`{"items": state["items"] + [x]}` or use a reducer). |
| Putting non-serializable objects (DB pool, `threading.Lock`, logger) in state | Checkpointer fails with `TypeError: cannot pickle` or JSON serialization error | Pass runtime dependencies via `context_schema` (`context=...`) or node closures. |
| Returning `None` from a node | No updates applied (or typing confusion) | Always return a `dict` (use `{}` if a node intentionally makes no state change). |
| Storing raw duplicated prompt text across keys | Bloated memory and checkpoint costs | Keep raw inputs once and derive formatted prompt strings inside the LLM node. |
| Assuming two parallel nodes can both update an unannotated key | `InvalidUpdateError` at super-step barrier | Either assign unique keys or attach a reducer via `Annotated[T, reducer]`. |

---

## 15. Best Practices

1. **Minimal state rule:** Only store raw data needed across nodes; compute formatting/prompt strings inside nodes on demand.
2. **Serializable by design:** Stick to `str`, `int`, `float`, `bool`, `dict`, `list`, `BaseMessage`, dataclasses, or Pydantic models.
3. **Never mutate inputs:** Treat the `state` passed into a node as read-only.
4. **Use descriptive key names:** Prefer `order_total` or `validation_errors` over vague keys like `data`, `result`, or `temp`.
5. **Separate state from runtime config:** Use `context_schema` for per-request credentials, tenant IDs, and service clients.

---

## 16. Comparison with Related Concepts

| Concept | Lifespan | Mutable by Nodes? | Persisted in Checkpoints? | Typical Use |
| :--- | :--- | :---: | :---: | :--- |
| **Graph State (`state_schema`)** | Across super-steps in a thread | Yes (via returned deltas) | Yes | Conversation messages, scores, plan, tool outputs |
| **Runtime Context (`context_schema`)** | Single invocation | No (read-only) | No | DB pools, API keys, user/tenant metadata |
| **Long-Term Store (`BaseStore`)** | Cross-thread / cross-session | Yes (explicit `.put()`) | Separate store DB | User preferences, learned memories |

---

## 17. Key Takeaways

- State is a per-step snapshot organized internally as independent **channels**.
- Unannotated fields default to `LastValue` (overwrite on single write, error on parallel collision).
- Nodes should treat `state` as read-only and return minimal partial update dicts.
- Keep state minimal, clean, and serializable so checkpointing and replay remain fast and reliable.

---

## 18. Interview Questions & Answers

**Q1: How does LangGraph represent state internally?**
> LangGraph maps each key in the state schema to an independent **channel**. By default, unannotated fields use a `LastValue` channel (single value, last-write-wins overwrite, fail-fast on concurrent writes in the same super-step). Fields wrapped in `Annotated[T, reducer]` use a `BinaryOperatorAggregate` channel that folds multiple updates via the reducer.

**Q2: Why shouldn't you put a database connection or HTTP client in LangGraph state?**
> Graph state is serialized by checkpointers after every super-step for persistence, replay, and human-in-the-loop interrupts. Live connections, sockets, and locks cannot be serialized cleanly and break replayability. They should be passed via `context_schema` (or dependency-injected closures) instead.

**Q3: Do two nodes running in the same super-step see each other's state updates?**
> No. Every node scheduled in super-step $t$ receives the exact same state snapshot from the end of super-step $t-1$. Their returned updates are merged together at the super-step barrier to produce snapshot $t$.

**Q4: What is the difference between `stream_mode="values"` and `stream_mode="updates"`?**
> `"values"` emits the full state snapshot after each super-step, which is useful for inspecting total progress. `"updates"` emits a dict mapping each executed node name to only the delta it returned, which is more compact and ideal for debugging ownership and UI incremental updates.

**Q5: What happens if a node mutates `state["list_field"].append("x")` and returns `{}`?**
> In-place mutation violates LangGraph's snapshot model. Checkpointers and stream listeners track updates returned by nodes, not hidden side effects—so the change may be lost across replays, break parallel isolation, or corrupt previous snapshots still referenced in memory.

**Q6: How does state differ from `context_schema` in LangGraph `>=1.0.0`?**
> State holds mutable, checkpointed workflow data evolving across super-steps. `context_schema` defines immutable, per-run runtime context (such as model choice, tenant ID, or DB handles) injected into nodes without polluting checkpoints.

---

## 19. Official Documentation & References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API — State](https://docs.langchain.com/oss/python/langgraph/graph-api#state)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python Reference](https://reference.langchain.com/python/langgraph/)

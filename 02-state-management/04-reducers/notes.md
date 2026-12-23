# Notes — Reducers

## 1. Introduction

In real-world agent workflows, multiple nodes frequently contribute to the **same** piece of state—parallel web searches returning citations, concurrent validators emitting audit logs, or multi-step loops appending tool traces. Without a merge strategy, LangGraph refuses concurrent writes (`InvalidUpdateError`). **Reducers** let you attach a pure merge function directly to a state field using `typing.Annotated`, turning conflicts into deterministic aggregation.

---

## 2. What Is a Reducer?

A **reducer** is a binary function with the conceptual signature:

```python
def reducer(existing: T, incoming: T) -> T: ...
```

Given the current value stored in a state channel (`existing`) and a new update emitted by a node (`incoming`), the reducer returns the combined value (`T`). You attach it to a schema field with:

```python
logs: Annotated[list[str], operator.add]
```

---

## 3. Why It Is Important

- **Enables Parallel Fan-Out/Fan-In:** Multiple parallel branches can safely emit updates to the same key within one super-step.
- **Accumulates History Across Loops:** Append logs, citations, retry notes, or intermediate results across iterative agent cycles instead of overwriting them.
- **Encodes Conflict Resolution in the Schema:** Rules like "deduplicate tags", "keep the highest confidence score", or "shallow-merge metadata dicts" live in one authoritative place instead of scattered across nodes.
- **Supports Reset & Deletion Patterns:** Well-designed custom reducers can handle sentinel values or `None` tombstones to remove keys cleanly.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`typing.Annotated[T, fn]`** | Python metadata wrapper telling LangGraph to manage field `T` with reducer function `fn`. |
| **`BinaryOperatorAggregate`** | LangGraph's internal channel class backing reducer-annotated fields. |
| **Fold Operation** | Applying the reducer sequentially across updates: $r(\dots r(s_t, u_1), \dots, u_m)$. |
| **Pure Function** | A function with no side effects that returns a **new** value without mutating `existing` in place. |
| **Commutative Reducer** | Order-independent: `r(a, b) == r(b, a)` (e.g., `max`, set union, numeric sum). |
| **Associative Reducer** | Grouping-independent: `r(r(a, b), c) == r(a, r(b, c))` (e.g., list concatenation, `max`, `merge_dicts`). |
| **Idempotent Reducer** | Applying the same update twice produces the same result: `r(r(a, b), b) == r(a, b)` (e.g., `merge_unique`, `keep_max`). |

---

## 5. How It Works Internally

When LangGraph compiles a schema containing `logs: Annotated[list[str], operator.add]`:

1. It detects the callable metadata in `Annotated[list[str], operator.add]`.
2. Instead of a `LastValue` channel, it creates a **`BinaryOperatorAggregate(list[str], operator.add)`** channel.
3. Initial value: if the input omits the field, `BinaryOperatorAggregate` attempts to instantiate a default value from the base type (e.g., `list()` → `[]`, `int()` → `0`, `dict()` → `{}`). For non-callable defaults or initial empty states, pass initial values explicitly or guard `if existing is None:`.
4. At the end of each super-step, all incoming updates `[u_1, u_2, ...]` for that channel are folded in deterministic order:
   $$
   s_{t+1}[k] = r\big(\dots r(s_t[k], u_1), \dots, u_m\big)
   $$
5. Note on parallel execution: even when `check_schema` and `check_permissions` run concurrently, their writes are collected in a deterministic order (matching node registration / task order) before folding—making associative and commutative reducers extra valuable so results never surprise you if graph wiring changes!

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    INIT["s_0: {input_id: 'doc-42', logs: []}"] --> A["Node: check_schema"]
    INIT --> B["Node: check_permissions"]
    A -->|"u_1: {logs: ['schema_ok:doc-42']}"| RED["BinaryOperatorAggregate (operator.add)"]
    B -->|"u_2: {logs: ['permissions_ok:doc-42']}"| RED
    RED --> S1["s_1: logs = ['schema_ok:doc-42', 'permissions_ok:doc-42']"]
    S1 --> FIN["Node: finalize"]
    FIN -->|"u_3: {logs: ['done(2 checks)']}"| RED2["BinaryOperatorAggregate (operator.add)"]
    RED2 --> S2["s_2: logs = [..., 'done(2 checks)']"]
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Construct | Module | Purpose |
| :--- | :--- | :--- |
| `Annotated[T, reducer_fn]` | `typing` | Attaches a binary reducer function `reducer_fn(existing, incoming)` to field `T`. |
| `operator.add` | `operator` | Built-in binary `+` operator (concatenates lists, adds numbers/strings). |
| `operator.or_` | `operator` | Built-in union operator (useful for `set` or Python dict merging `a \| b`). |
| `add_messages` | `langgraph.graph.message` | Specialized LangGraph reducer for chat messages (covered in Lesson 05). |
| `BinaryOperatorAggregate` | `langgraph.channels` | Internal channel implementing reducer folding. |

---

## 8. Syntax & Code Explanations

### Built-in `operator.add` ([code/01_add_reducer.py](./code/01_add_reducer.py))
```python
class AuditState(TypedDict):
    input_id: str
    logs: Annotated[list[str], operator.add]
```
- Notice nodes still return a **list** containing only the new item(s): `{"logs": ["schema_ok:doc-42"]}`, **not** a bare string `"schema_ok:doc-42"` (which would raise `TypeError: can only concatenate list (not "str") to list`).
- Both parallel branches fan in cleanly into `finalize`, where `len(state["logs"])` equals `2`.

### Custom Pure Reducers ([code/02_custom_reducer.py](./code/02_custom_reducer.py))
```python
def merge_unique(existing: list[str], incoming: list[str]) -> list[str]:
    seen = set(existing)
    merged = list(existing)
    for item in incoming:
        if item not in seen:
            seen.add(item)
            merged.append(item)
    return merged


def keep_max(existing: float, incoming: float) -> float:
    return max(existing, incoming)
```
- `merge_unique` copies `existing` into `merged = list(existing)` so it **never** mutates the previous checkpoint snapshot in place.
- `keep_max` is pure, commutative (`max(a, b) == max(b, a)`), associative, and idempotent.

---

## 9. Step-by-Step Implementation

1. **Identify shared-write fields:** Look for keys updated by multiple parallel branches or accumulated across cycles.
2. **Select or write a reducer:**
   - Append-only lists → `operator.add`
   - Numeric sums → `operator.add`
   - Deduplicated lists / best score / shallow dict merge → custom pure function
   - LLM message history → `add_messages` (Lesson 05)
3. **Annotate the schema field** with `Annotated[FieldType, reducer_fn]`.
4. **Update node return types** to match `incoming` (e.g., return `{"logs": ["entry"]}` for `list[str]`).
5. **Test edge cases:** empty initial value, duplicate entries, reversed update order (`reducer(a, b)` vs `reducer(b, a)`).

---

## 10. Practical Examples (`langgraph>=1.0.0`)

### Example A: Shallow Dict Merge with Key Deletion
```python
from typing import Annotated, Any, TypedDict


def merge_dicts(
    existing: dict[str, Any] | None,
    incoming: dict[str, Any] | None,
) -> dict[str, Any]:
    """Merge dicts shallowly; setting a key's value to None deletes it."""
    merged = dict(existing or {})
    for key, value in (incoming or {}).items():
        if value is None:
            merged.pop(key, None)
        else:
            merged[key] = value
    return merged


class MetaState(TypedDict):
    metadata: Annotated[dict[str, Any], merge_dicts]
```

### Example B: Bounded Sliding Window (Prevent Unbounded Growth)
```python
def keep_last_n(n: int):
    def _reducer(existing: list[str], incoming: list[str]) -> list[str]:
        return (list(existing) + list(incoming))[-n:]
    return _reducer
```

---

## 11. Expected Output

> **Illustrative Output** (since `langgraph` is not preinstalled in this audit environment; run locally with `langgraph>=1.0.0`):

For `01_add_reducer.py`:
```text
{'input_id': 'doc-42', 'logs': ['schema_ok:doc-42', 'permissions_ok:doc-42', 'done(2 checks)']}
```

For `02_custom_reducer.py`:
```text
{'tags': ['langgraph', 'python', 'agents', 'memory'], 'best_score': 0.89}
```
*(Notice `'python'` appears only once because `merge_unique` deduplicates while preserving insertion order, and `best_score` resolves to `0.89`.)*

---

## 12. Real-World Applications

- **Parallel RAG & Hybrid Search:** Combining lexical (`BM25`), dense vector, and graph retrieval documents with deduplication by document ID.
- **Multi-Agent Research:** Gathering citations, findings, and errors from concurrent sub-agents into one consolidated state.
- **Guardrail & Audit Logging:** Appending compliance check events from independent parallel policy nodes.
- **Evaluation & Confidence Tracking:** Tracking `best_score` or total token cost across retry loops.

---

## 13. Advantages & Limitations

### Advantages
- Eliminates `InvalidUpdateError` on legitimate multi-writer fields.
- Clean separation of merge logic from node business logic.
- Enables rich domain rules (deduplication, tombstones, bounding, min/max) directly in the schema.

### Limitations
- Unbounded `operator.add` lists grow indefinitely across loops/conversations, bloating checkpoints and memory.
- Overwriting/replacing an `operator.add` list completely requires a custom reducer (e.g., accepting a reset sentinel) or a dedicated reset command.
- Non-pure reducers that mutate `existing` silently corrupt prior checkpoint snapshots.

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Returning a scalar instead of a list (`{"logs": "ok"}`) with `operator.add` | `TypeError: can only concatenate list (not "str") to list` | Wrap single items in a list: `{"logs": ["ok"]}`. |
| Mutating `existing` inside a custom reducer (`existing.extend(incoming); return existing`) | Time-travel/previous checkpoints appear unexpectedly mutated | Copy first: `merged = list(existing)` or `dict(existing)`. |
| Using `operator.add` for chat messages instead of `add_messages` | Duplicate messages on retry; cannot update or delete by ID | Use `MessagesState` / `add_messages` (Lesson 05). |
| Forgetting to handle `existing` being `None` in custom reducers | `TypeError: 'NoneType' object is not iterable` | Use `existing = existing or []` (or explicit initial state value). |
| Using non-commutative reducer for parallel writes expecting fixed order | Flaky ordering when graph topology changes | Make reducers commutative/associative, or sort deterministically before returning. |

---

## 15. Best Practices

1. **Always return a fresh object** from custom reducers—never mutate `existing` or `incoming`.
2. **Design for commutativity & associativity** whenever parallel nodes write to the channel.
3. **Bound list growth** in long-running loops using a sliding-window reducer or periodic pruning.
4. **Unit-test reducers standalone** (they are just pure Python functions `r(a, b)`!).
5. **Prefer `add_messages` over `operator.add`** specifically for LangChain message lists.

---

## 16. Comparison with Related Concepts

| Reducer | Target Type | Supports Update by ID? | Supports Deletion? | Deduplicates? | Best For |
| :--- | :--- | :---: | :---: | :---: | :--- |
| Default (`LastValue`) | Any | N/A | Overwrite | N/A | Single-writer status, config, current draft |
| `operator.add` | `list`, `int`, `float`, `str` | No | No | No | Append-only logs, numeric sums |
| Custom `merge_unique` | `list[str]` / objects | Custom | Custom | Yes | Hybrid search tags, unique citations |
| Custom `merge_dicts` | `dict[str, Any]` | Yes (by key) | Yes (`None` tombstone) | Yes (by key) | Shared metadata, feature flags |
| `add_messages` | `list[AnyMessage]` | Yes (by `msg.id`) | Yes (`RemoveMessage`) | Yes (by `msg.id`) | Conversational LLM histories |

---

## 17. Key Takeaways

- Attach reducers with `Annotated[Type, reducer_fn]` to convert `LastValue` channels into `BinaryOperatorAggregate` channels.
- Reducers let parallel branches update the same state key safely without `InvalidUpdateError`.
- Keep custom reducers pure (no in-place mutation), deterministic, and ideally commutative/associative.
- Never use plain `operator.add` for chat history when you need ID-based updates or deletions—use `add_messages`.

---

## 18. Interview Questions & Answers

**Q1: How do you prevent `InvalidUpdateError` when two parallel nodes write to the same `logs` list?**
> Annotate the field with a reducer such as `logs: Annotated[list[str], operator.add]`. This replaces the default `LastValue` channel with a `BinaryOperatorAggregate` channel that folds both parallel updates into one combined list.

**Q2: What happens if a custom reducer mutates `existing` in place (e.g., `existing.append(...)`)?**
> In-place mutation modifies the list object shared with prior checkpoint snapshots in memory, breaking replay/time-travel fidelity and introducing subtle debugging bugs. Always construct and return a new container (`list(existing) + ...`).

**Q3: Why should reducers ideally be associative and commutative for parallel graphs?**
> In concurrent fan-out/fan-in workflows, branch completion timing shouldn't alter semantics. Commutative (`r(a,b) == r(b,a)`) and associative (`r(r(a,b),c) == r(a,r(b,c))`) reducers guarantee identical outcomes regardless of merge order or branch refactoring.

**Q4: How can a node clear or delete a key inside a reducer-managed `dict` field?**
> Write a custom `merge_dicts` reducer that treats a sentinel value (commonly `None` or a custom `_DELETE = object()`) as a tombstone, calling `merged.pop(key, None)` instead of setting the key.

**Q5: What is the difference between `operator.add` and `add_messages` on a list?**
> `operator.add` blindly concatenates lists (allowing duplicates and offering no update or removal semantics). `add_messages` converts message-like inputs into `BaseMessage` objects, assigns IDs if missing, upserts existing messages sharing the same `id`, and processes `RemoveMessage(id=...)` deletions.

**Q6: How do you handle `None` safely in a custom reducer?**
> Guard both inputs (`existing = existing or []`, `incoming = incoming or []`) or choose an explicit identity default so the first write to an uninitialized channel never raises `TypeError`.

---

## 19. Official Documentation & References

- [LangGraph Graph API — Reducers](https://docs.langchain.com/oss/python/langgraph/graph-api#reducers)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [Python `typing.Annotated` Docs](https://docs.python.org/3/library/typing.html#typing.Annotated)
- [Python `operator` Module](https://docs.python.org/3/library/operator.html)

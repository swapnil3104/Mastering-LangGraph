# Notes — Custom Reducers

> Module: **12 — Advanced LangGraph** | Subtopic: **06 — Custom Reducers**

---

## 1. Introduction

Whenever two parallel nodes finish in the same superstep—or a cyclic node revisits a key across steps—LangGraph must know how to combine their outputs into the next state snapshot. For plain `TypedDict` fields, LangGraph uses a `LastValue` channel that **rejects** multiple concurrent writes with `InvalidUpdateError`. Attaching a **reducer** (`Annotated[T, reducer_fn]`) transforms that field into a `BinaryOperatorAggregate` channel capable of safely folding arbitrarily many updates.

## 2. What Is the Concept

A **reducer** is a pure binary function `(current_value, new_update) -> next_value` bound to a state key via `typing.Annotated`:

```python
tags: Annotated[list[str], dedupe_list]
```

Built-in examples like `operator.add` merely concatenate lists or add numbers. **Custom reducers** encode domain-specific merge semantics:
- **Deduping & Upserting** (merge lists/records by ID without duplicates)
- **Deep/Shallow Dict Merging** (let parallel branches contribute disjoint keys to a shared metadata dict)
- **Sliding-Window Capping** (keep only the last `N` events so state stays bounded)
- **Monotonic Aggregation** (track `max` confidence, `min` latency, or logical OR of `error_occurred`)

## 3. Why It Is Important

- **Race-Free Parallelism:** Enables diamond fan-out and `Send` map-reduce nodes to write to shared keys without raising `InvalidUpdateError`.
- **Bounded Memory Growth:** Capping reducers enforce hard size limits automatically at the barrier—no node can accidentally forget to trim.
- **Cleaner Nodes:** Nodes emit minimal deltas (`{"metrics": {"latency_ms": 120}}`) instead of defensively copying and merging whole dicts.
- **Deterministic Checkpointing:** Pure reducers produce consistent snapshots regardless of thread scheduling latency.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`BinaryOperatorAggregate`** | Internal Pregel channel executing `state = reducer(state, update)` for each write. |
| **Pure Function** | Function returning a new object without mutating `current_value` or `new_update` in place. |
| **Associativity** | `(a ⊕ b) ⊕ c == a ⊕ (b ⊕ c)` — ensures consistent grouping across sequential/batched commits. |
| **Commutativity** | `a ⊕ b == b ⊕ a` — ideal when parallel nodes can finish in arbitrary order. |
| **Idempotency** | `a ⊕ a == a` — ensures retried/replayed writes do not duplicate entries. |
| **Reset / Bypass (`Overwrite`)** | `langgraph.types.Overwrite(val)` replaces the stored channel value without invoking the reducer. |

## 5. How It Works Internally

1. At compilation, LangGraph inspects `state_schema` annotations. Every `Annotated[T, callable]` creates a `BinaryOperatorAggregate` channel using `callable` as its merge operator.
2. During the **Update Phase** at the superstep barrier, Pregel collects all updates written to that channel during the superstep.
3. Unless an update is wrapped in **`Overwrite(value)`**, LangGraph folds each write sequentially into the existing value:
   - `next_val = reducer(prev_val, write_1)`
   - `next_val = reducer(next_val, write_2)`
4. If an update *is* wrapped in **`Overwrite(value)`**, the runtime bypasses the reducer and sets the channel directly to `value` (note: multiple conflicting `Overwrite` writes in the same superstep are rejected).
5. **Channel Ordering:** LangGraph orders concurrent task writes deterministically by task registration/execution order inside Pregel, so even non-commutative reducers like list append remain reproducible—though commutative/order-independent reducers are far safer for evolving topologies.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    B1["Branch A\nreturns {'tags': ['py', 'ai'], 'score': 0.72}"]
    B2["Branch B\nreturns {'tags': ['ai', 'rag'], 'score': 0.88}"]
    B1 --> BARRIER["Superstep Barrier"]
    B2 --> BARRIER
    BARRIER --> CHECK{"Wrapped in\nOverwrite(...)?"}
    CHECK -- No --> RED1["dedupe_list(prev, w1) -> dedupe_list(..., w2)"]
    CHECK -- No --> RED2["keep_max(prev, 0.72) -> keep_max(..., 0.88)"]
    CHECK -- Yes --> OVR["Replace channel directly\n(bypass reducer)"]
    RED1 --> NEXT[("Next State Snapshot\ntags=['py','ai','rag']\nscore=0.88")]
    RED2 --> NEXT
    OVR --> NEXT
```

## 7. Important APIs, Classes, Methods & Parameters

- **`Annotated[Type, reducer_fn]`**: Binds a custom reducer `(existing: Type, update: Type) -> Type` to a `StateGraph` key.
- **`from langgraph.types import Overwrite`**:
  - `Overwrite(value)` — bypasses the channel's reducer for one update (e.g., resetting a list or replacing a merged dict).
- **Standard library helpers**: `operator.add` (list concat / numeric sum), `operator.or_` (dict union / bitwise OR — watch out for in-place mutation!).
- **Type mismatch flexibility**: Reducers can accept a slightly different update type from the stored state type (e.g., accepting `dict | None` to handle clearing, or merging `list[Item]` by ID into a `dict[str, Item]`).

## 8. Syntax & Code Explanations

```python
from typing import Annotated, Any, TypedDict
from langgraph.types import Overwrite

def dedupe_preserve_order(left: list[str] | None, right: list[str] | None) -> list[str]:
    """Pure, idempotent union preserving first-seen order."""
    seen: dict[str, None] = {}
    for item in (left or []):
        seen[item] = None
    for item in (right or []):
        seen[item] = None
    return list(seen.keys())

def deep_merge_dicts(left: dict[str, Any] | None, right: dict[str, Any] | None) -> dict[str, Any]:
    """Recursively merge nested dicts WITHOUT mutating inputs."""
    base = dict(left or {})
    for key, value in (right or {}).items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            base[key] = deep_merge_dicts(base[key], value)
        else:
            base[key] = value
    return base

def keep_last_n(limit: int):
    """Factory returning a bounded sliding-window reducer."""
    def _reducer(left: list[str] | None, right: list[str] | None) -> list[str]:
        return ((left or []) + (right or []))[-limit:]
    return _reducer
```

- Always guard `left or []` / `left or {}` so initialization or `None` updates never raise `TypeError`.
- **Never mutate `left` directly** (e.g., avoid `left.update(right); return left`), because Pregel may compare or retain references to prior snapshots.

## 9. Step-by-Step Implementation

1. Audit every state key that can be written by >1 node in a superstep or accumulated across loops.
2. Choose the weakest/cleanest merge semantic: append, dedupe, deep-merge, upsert-by-ID, bounded window, or monotonic min/max.
3. Implement each reducer as a **pure function** handling `None`/empty inputs.
4. Annotate `State` fields with `Annotated[T, my_reducer]`.
5. Use `Overwrite(reset_value)` inside reset/compaction nodes instead of ugly sentinel dictionaries (`{"__clear__": True}`).
6. Unit-test reducers directly in isolation (associativity, idempotency, empty inputs, immutability) before wiring into the graph.

## 10. Practical Examples

See the complete offline runnable script at [`code/01_custom_reducers.py`](./code/01_custom_reducers.py), which demonstrates:

1. Parallel branches writing concurrently to **deduplicated tags**, **deeply merged metrics**, a **bounded sliding-window event log (`limit=3`)**, and a **monotonic `max` confidence score**.
2. Idempotency checks proving repeated updates don't duplicate items.
3. Resetting reducer-backed keys cleanly with **`Overwrite`** from `langgraph.types`.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== 1. Parallel Fan-Out with Custom Reducers ===
Tags (deduped): ['langgraph', 'python', 'rag', 'cache']
Metrics (deep merged): {'latency': {'db_ms': 12, 'search_ms': 45}, 'counts': {'hits': 3}}
Recent events (capped at 3): ['b_step_2', 'c_step_1', 'final_join']
Max score (monotonic): 0.91

=== 2. Bypassing Reducer via Overwrite ===
After reset: tags=[] | max_score=0.0
All custom reducer assertions passed.
```

## 12. Real-World Applications

- **RAG Document Deduplication:** Parallel retrievers return overlapping chunks; an upsert-by-ID reducer keeps unique docs while retaining highest relevance score.
- **Distributed Telemetry Aggregation:** Parallel tool nodes emit nested latency/token dicts merged automatically into `metrics`.
- **Bounded Audit Buffers:** Capped sliding-window reducers keep `recent_errors` from bloating checkpoints during incident storms.
- **Consensus / Voting Scores:** `max` / `min` / weighted-average reducers track ensemble confidence cleanly across `Send` workers.

## 13. Advantages & Limitations

**Advantages**
- Eliminates `InvalidUpdateError` for concurrent writes declaratively at the schema level.
- Guarantees invariants (uniqueness, size caps, monotonicity) globally regardless of which node writes.
- `Overwrite` eliminates custom reset-sentinel hacks.

**Limitations**
- Subtle bugs if a reducer mutates inputs in place or assumes non-`None` arguments.
- Using `dict`/function factories requires clean module-level serialization safety if schemas are introspected.
- Overly clever reducers hide unexpected mutations (e.g., silently dropping items).

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Mutating `left` in place (`left.append(...)`) | Corrupted historical checkpoints or unexpected duplicates | Always return a **new** list/dict copy. |
| Returning `None` from a reducer accidentally | Downstream nodes hit `TypeError: 'NoneType' is not iterable` | Always handle `None` defensively and return the typed collection. |
| Using custom sentinel dicts (`{"_reset": True}`) | Pollutes type annotations and breaks `dict` callers | Use `Overwrite(value)` from `langgraph.types`. |
| Two parallel nodes returning `Overwrite(...)` on the same key | `InvalidUpdateError` (conflicting overwrites) | Ensure only a single barrier/coordinator node emits `Overwrite`. |
| Forgetting to unit-test reducer edge cases | Silent data loss during parallel `Send` fan-out | Write property tests for empty, duplicate, and reordered inputs. |

## 15. Best Practices

- **Keep reducers pure, short, and deterministic.**
- **Prefer idempotent reducers** (dedup/upsert/max) when combining with node retries or replay.
- **Handle `None` gracefully** in both `left` and `right` parameters.
- **Document merge rules right in the reducer docstring** so teammates know whether duplicates are dropped, overwritten, or kept.
- **Use `Overwrite` explicitly** for intentional resets/compactions instead of sentinel flags.

## 16. Comparison with Related Concepts

| Pattern | Parallel Writes Allowed? | Deduplicates/Caps? | Bypassable? | Best For |
| :--- | :---: | :---: | :---: | :--- |
| Plain key (`LastValue`) | No | N/A | N/A | Single-writer status fields |
| `operator.add` | Yes | No | With `Overwrite` | Simple append-only logs |
| Custom reducer | Yes | **Yes** | With `Overwrite` | Dedup, deep merge, bounded buffers, scoring |
| `Overwrite(value)` | Single writer only | Replaces wholly | Is the bypass | Resets, compaction, pruning |

## 17. Key Takeaways

1. Custom reducers turn `TypedDict` keys into conflict-free `BinaryOperatorAggregate` channels.
2. Always write reducers as **pure functions** returning fresh objects—never mutate `left` or `right`.
3. Strive for **associative, commutative, idempotent** merge logic for reliable parallel fan-out and retries.
4. Use **`Overwrite(value)`** from `langgraph.types` to bypass reducers cleanly during resets or compaction.
5. Guard `None` inputs defensively in every custom reducer.

## 18. Interview Questions & Answers

1. **Q: Why must a LangGraph reducer avoid mutating its `left` argument in place?**
   **A:** LangGraph may hold references to `left` for snapshot comparison, debugging, or prior checkpoint state. Mutating it in place can corrupt history or break change detection across supersteps.

2. **Q: What makes a reducer "idempotent," and why is that valuable with retries and replays?**
   **A:** A reducer is idempotent if applying the same update twice yields the same state (`f(f(s, u), u) == f(s, u)`). Examples like dedupe-by-ID or `max` prevent accidental duplication if a step is replayed or retried.

3. **Q: How do you completely replace a list or dict that uses a custom reducer in LangGraph `>=1.0.0`?**
   **A:** Wrap the new value in `Overwrite(new_value)` imported from `langgraph.types`. Pregel skips calling the reducer for that update and stores `new_value` directly.

4. **Q: Can two parallel nodes both return `Overwrite(...)` for the same key in one superstep?**
   **A:** No—conflicting overwrites cannot be merged without ambiguity, so LangGraph raises `InvalidUpdateError`. Emit `Overwrite` from a single dedicated join/reset node.

5. **Q: Why is `operator.add` risky for long-running cyclic graphs?**
   **A:** It appends unboundedly on every iteration, inflating memory, prompt size, and checkpoint serialization cost. Pairing a bounded sliding-window reducer or periodic `Overwrite` compaction keeps state finite.

## 19. Official Documentation & References

- [Use Graph API — Reducers & Overwrite](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

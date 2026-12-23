# Notes — State Updates

## 1. Introduction

Every LangGraph node transforms state by returning an **update dictionary**. One of the most frequent misconceptions among newcomers coming from pure functional pipelines is thinking a node must return the *entire* state dict to avoid losing keys. In LangGraph, the opposite is true: returning only the keys you actually changed—a **partial state update**—is both correct and strongly recommended.

---

## 2. What Are State Updates?

A **state update** is the partial dictionary returned by a node at the end of its execution (for example, `{"grade": "A"}`). Each key-value pair targets that specific key's **channel** in the graph state:

- **Specified keys** are updated according to the channel's merge rule (by default, **overwrite** via `LastValue`).
- **Omitted keys** retain their exact existing values untouched.

---

## 3. Why It Is Important

- **Concurrency Safety:** If Node A returns `{**state, "a": 1}` and Node B returns `{**state, "b": 2}` in parallel, they both appear to write *every* key in `state`, causing `InvalidUpdateError` conflicts even on keys they never intended to modify!
- **Smaller Stream & Checkpoint Deltas:** `stream_mode="updates"` and checkpoint diffs stay tiny and easy to audit.
- **Clear Ownership:** Reading `return {"grade": grade}` immediately tells reviewers which node is the single writer for `grade`.
- **Fewer Stale-Write Bugs:** Never accidentally reset a field that another branch or earlier step updated.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Partial Update (Delta)** | Returning only the subset of state keys modified by a node. |
| **Default Overwrite (`LastValue`)** | The default channel behavior when no reducer is attached: incoming value replaces the prior value. |
| **Full-State Return Anti-Pattern** | Returning `{**state, "x": 1}` or mutating and returning `state`, falsely signaling writes to untouched channels. |
| **Single-Writer Ownership** | Design pattern where each unannotated state key is written by only one node per super-step. |
| **`InvalidUpdateError`** | Exception raised when multiple nodes write to the same `LastValue` channel within a single super-step. |
| **No-Op Return (`{}`)** | Returning an empty dict when a node only performs validation, logging, or side effects. |

---

## 5. How It Works Internally

During a super-step, LangGraph collects every node's returned dict as a list of `(channel_name, value)` writes:

1. For `{"grade": "A"}`, only **one** write is emitted: `("grade", "A")`. Channels `title`, `raw_score`, and `approved` receive zero writes and keep their prior values unchanged.
2. For `{**state, "grade": "A"}`, writes are emitted for **all four** keys: `title`, `raw_score`, `grade`, and `approved`.
3. At the super-step barrier, each `LastValue` channel checks how many writes arrived:
   - `0 writes` → keep previous value.
   - `1 write` → replace previous value with the new value.
   - `>= 2 writes` → raise **`InvalidUpdateError`** (`At key '...': Can receive only one value per step`).

This strict check guarantees parallel execution never silently drops a node's work.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    S0["s_0: {title, raw_score: 94, grade: '', approved: False}"] --> N1["Node: assign_grade"]
    N1 -->|"partial delta: {grade: 'A'}"| M1["Channel Merge (other keys untouched)"]
    M1 --> S1["s_1: {title, raw_score: 94, grade: 'A', approved: False}"]
    S1 --> N2["Node: evaluate_approval"]
    N2 -->|"partial delta: {approved: True}"| M2["Channel Merge (other keys untouched)"]
    M2 --> S2["s_2: {title, raw_score: 94, grade: 'A', approved: True}"]
```

For contrast, if two parallel nodes both emit a write to `approved` (or both return `{**state, ...}`), the merge barrier halts with `InvalidUpdateError`:

```mermaid
flowchart LR
    ST["Parallel Start"] --> A["Node A returns {approved: True}"]
    ST --> B["Node B returns {approved: False}"]
    A & B --> CH["LastValue channel 'approved'"]
    CH --> ERR["InvalidUpdateError (2 writes in 1 super-step)"]
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Construct | Module | Purpose |
| :--- | :--- | :--- |
| `node(state) -> dict` | User-defined | Returns a partial dictionary targeting only changed keys. |
| `app.stream(inputs, stream_mode="updates")` | `CompiledStateGraph` | Streams `{node_name: delta_dict}` after every super-step. |
| `app.stream(inputs, stream_mode="values")` | `CompiledStateGraph` | Streams the full snapshot after every super-step. |
| `InvalidUpdateError` | `langgraph.errors` | Raised when concurrent nodes collide on a `LastValue` channel. |
| `app.update_state(config, values, as_node=...)` | `CompiledStateGraph` | Applies a manual partial update to a checkpointed thread (used in HITL/time-travel). |

---

## 8. Syntax & Code Explanations

### Sequential Overwrite ([code/01_state_update.py](./code/01_state_update.py))
```python
def write_v1(state: DraftState) -> dict[str, Any]:
    return {"draft": f"Initial draft about {state['topic']}.", "version": 1}


def revise_v2(state: DraftState) -> dict[str, Any]:
    return {
        "draft": f"{state['draft']} Added concrete examples.",
        "version": state["version"] + 1,
    }
```
- `write_v1` overwrites `draft` and `version` while leaving `topic` untouched.
- `revise_v2` reads the updated `draft` and `version` from super-step 1 and overwrites them again in super-step 2.

### Partial Key Ownership ([code/02_partial_state_update.py](./code/02_partial_state_update.py))
```python
def assign_grade(state: ReportState) -> dict[str, Any]:
    score = state["raw_score"]
    grade = "A" if score >= 90 else "B" if score >= 75 else "C"
    return {"grade": grade}


def evaluate_approval(state: ReportState) -> dict[str, Any]:
    return {"approved": state["grade"] in {"A", "B"}}
```
- Each node writes strictly **one** owned key. Even if you added another node in parallel with `evaluate_approval` writing `"feedback"`, zero conflicts occur.

---

## 9. Step-by-Step Implementation

1. **Map out key ownership:** For each key in your state schema, list which node(s) write to it.
2. **Ensure sequential separation or unique keys:** If two nodes run concurrently, either give them disjoint keys or attach a reducer (Lesson 04).
3. **Return only modified keys:** Avoid `{**state, ...}` and avoid returning `state` directly.
4. **Verify deltas via streaming:** Use `stream_mode="updates"` during development to inspect exactly what each node emits.
5. **Handle read-only nodes explicitly:** Return `{}` from validation or notification nodes that change no state.

---

## 10. Practical Example (`langgraph>=1.0.0`)

```python
from typing import Any, TypedDict
from langgraph.graph import END, START, StateGraph


class ReportState(TypedDict):
    title: str
    raw_score: int
    grade: str
    approved: bool


def assign_grade(state: ReportState) -> dict[str, Any]:
    score = state["raw_score"]
    grade = "A" if score >= 90 else "B" if score >= 75 else "C"
    return {"grade": grade}


def evaluate_approval(state: ReportState) -> dict[str, Any]:
    return {"approved": state["grade"] in {"A", "B"}}


builder = StateGraph(ReportState)
builder.add_node("assign_grade", assign_grade)
builder.add_node("evaluate_approval", evaluate_approval)
builder.add_edge(START, "assign_grade")
builder.add_edge("assign_grade", "evaluate_approval")
builder.add_edge("evaluate_approval", END)

app = builder.compile()
for event in app.stream(
    {"title": "Q4 Review", "raw_score": 94, "grade": "", "approved": False},
    stream_mode="updates",
):
    print(event)
```

---

## 11. Expected Output

> **Illustrative Output** (since `langgraph` is not preinstalled in this audit environment; run locally with `langgraph>=1.0.0`):

For `01_state_update.py`:
```text
{'topic': 'State Updates', 'draft': 'Initial draft about State Updates. Added concrete examples.', 'version': 2}
```

For `02_partial_state_update.py`:
```text
{'title': 'Q4 Review', 'raw_score': 94, 'grade': 'A', 'approved': True}
{'title': 'Q4 Review', 'raw_score': 68, 'grade': 'C', 'approved': False}
```

With `stream_mode="updates"` on score `94`:
```text
{'assign_grade': {'grade': 'A'}}
{'evaluate_approval': {'approved': True}}
```

---

## 12. Real-World Applications

- **Document Review Pipelines:** Separate nodes for `assign_grade`, `check_compliance`, `extract_summary`, and `evaluate_approval`, each owning one field.
- **Iterative Drafting Loops:** Overwriting `draft` and incrementing `version` across critique/revision cycles.
- **Human-in-the-Loop Overrides:** Using `app.update_state(config, {"approved": True})` to patch just a single channel before resuming a paused thread.

---

## 13. Advantages & Limitations

### Advantages
- Minimal payload overhead in streams, logs, and checkpoints.
- Safe by default against silent parallel overwrite bugs (`InvalidUpdateError`).
- Easy unit testing: assert `assign_grade(sample_state) == {"grade": "A"}`.

### Limitations
- Overwrite semantics lose historical intermediate values unless you explicitly store a list with a reducer (e.g., `draft_history`).
- Returning a typo'd key name in a `TypedDict` graph is silently ignored at runtime (catch with `mypy`/`pyright` static checking).

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Returning `{**state, "grade": "A"}` in parallel nodes | `InvalidUpdateError: Can receive only one value per step` on untouched keys like `title` | Return only `{"grade": "A"}`. |
| Typo in returned key (`{"grde": "A"}`) | `grade` stays empty; LangGraph ignores undeclared keys on `TypedDict` | Enable `mypy`/`pyright` and write focused unit tests asserting exact dict keys. |
| Mutating `state` directly and returning `state` | Same parallel collision problem + corrupted prior snapshots | Treat `state` as immutable and construct a fresh partial dict. |
| Returning `{"approved": None}` unintentionally | Overwrites existing boolean with `None` | Omit the key instead of setting it to `None` unless you explicitly intend to clear it. |

---

## 15. Best Practices

1. **Always return minimal partial dicts**—never spread `**state`.
2. **Design disjoint key ownership** for parallel fan-out branches whenever values shouldn't be combined.
3. **Prefer `stream_mode="updates"`** while debugging so typos and unwanted writes jump out immediately.
4. **Use `app.update_state(...)` sparingly and deliberately** with `as_node` when injecting manual state edits.
5. **Pair `dict` return types with `TypedDict` or unit tests** to catch misspelled keys early.

---

## 16. Comparison with Related Concepts

| Pattern | Writes Per Node | Parallel-Safe? | Preserves History? | When to Use |
| :--- | :--- | :---: | :---: | :--- |
| **Partial Overwrite (`LastValue`)** | Only owned keys | Yes (if disjoint keys) | No (latest value only) | Status flags, current draft, single scores |
| **Full-State Return (`{**state, ...}`)** | All keys | No (`InvalidUpdateError`) | No | Never (anti-pattern) |
| **Reducer (`Annotated[T, fn]`)** | Partial delta | Yes (same key!) | Depends on reducer | Logs, parallel search results, messages |

---

## 17. Key Takeaways

- Omitted keys are preserved automatically; never return unchanged fields.
- Default channels use `LastValue`: single writes overwrite, concurrent writes raise `InvalidUpdateError`.
- Partial updates keep streaming payloads compact and make unit testing trivial.
- Use `stream_mode="updates"` to verify exact per-node deltas.

---

## 18. Interview Questions & Answers

**Q1: If a node returns `{"grade": "A"}`, what happens to `title`, `raw_score`, and `approved`?**
> They remain completely unchanged in state. LangGraph only emits a channel write for keys explicitly present in the returned dictionary.

**Q2: Why is `return {**state, "grade": "A"}` considered an anti-pattern in LangGraph?**
> Spreading `**state` signals a write to *every* channel in the schema. In parallel fan-out branches, two nodes spreading `**state` will collide on untouched keys and crash with `InvalidUpdateError`. It also bloats `stream_mode="updates"` output and hides which node owns which field.

**Q3: What error does LangGraph raise when two parallel nodes write to the same unannotated key in one super-step?**
> `InvalidUpdateError` (`langgraph.errors.InvalidUpdateError`), because unannotated keys default to a `LastValue` channel that allows at most one write per super-step.

**Q4: How does returning `{}` differ from returning `None` in a node?**
> Returning `{}` explicitly represents a valid no-op update—no channel writes are applied and all state persists unchanged. Always return a `dict` (`{}`) rather than `None` for clarity and type consistency.

**Q5: What happens if a node accidentally returns an undeclared key name in a `TypedDict` state schema?**
> By default, LangGraph ignores keys that are not declared in the schema's channels (they are not persisted into state). Static type checkers (`mypy`/`pyright`) or unit tests should be used to catch misspelled keys.

**Q6: How can you inspect every partial update produced during a run?**
> Call `app.stream(inputs, stream_mode="updates")`, which yields `{node_name: delta_dict}` after each node finishes in a super-step.

---

## 19. Official Documentation & References

- [LangGraph Graph API — State Updates](https://docs.langchain.com/oss/python/langgraph/graph-api#state)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Streaming](https://docs.langchain.com/oss/python/langgraph/streaming)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

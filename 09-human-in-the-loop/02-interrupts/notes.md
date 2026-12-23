# Notes — Interrupts

> Module: **09 — Human-in-the-Loop** | Subtopic: **02**

---

## 1. Introduction

Every human-in-the-loop interaction in LangGraph rests on **interrupts**: the mechanism that pauses a running graph cleanly, records exactly where execution stopped, exposes structured context to the outside world, and later restarts execution with a human-supplied value. Understanding the exact mechanics of interrupts separates reliable production workflows from subtle bugs involving duplicated side effects, mismatched resume values, or swallowed exceptions.

## 2. What Is the Concept?

LangGraph supports **two kinds of interrupts**:

1. **Dynamic interrupts (`interrupt(value)`):** Called directly inside node code at runtime. You can decide conditionally whether to pause, emit any JSON-serializable payload, call `interrupt()` multiple times in one node, or pause parallel branches independently.
2. **Static breakpoints (`interrupt_before` / `interrupt_after`):** Declared when calling `builder.compile(checkpointer=..., interrupt_before=[...], interrupt_after=[...])`. Execution always pauses right before entering or right after leaving the listed node names—without returning a custom payload.

## 3. Why It Is Important

- **Precision:** Pause *only* when runtime conditions warrant human input (e.g., confidence `< 0.7` or risky action).
- **Zero-Wait Scaling:** Suspending releases the thread/coroutine completely so thousands of paused approvals consume only database storage.
- **Correctness Under Replay:** Knowing *how* resume values match `interrupt()` calls prevents silent data corruption when refactoring nodes.
- **Parallel Safety:** Fan-out workflows can collect independent approvals from multiple teams simultaneously without blocking one another.

## 4. Core Concepts & Terminology

- **`interrupt(value)`:** Pauses the current task and returns `value` to the caller under `__interrupt__` (and `state.interrupts`). On resume, it returns the resume value supplied via `Command(resume=...)`.
- **`GraphInterrupt`:** Internal exception raised by `interrupt()` to unwind the current node cleanly back to the Pregel runtime.
- **`Interrupt`:** Dataclass/object surfaced in `result["__interrupt__"]` and `graph.get_state(config).interrupts`, exposing:
  - `.value`: The payload originally passed to `interrupt()`.
  - `.id`: Unique identifier for this specific interrupt task (used when resuming multiple parallel interrupts).
- **Call-Order Index:** Within a single node invocation, LangGraph tracks `interrupt()` calls by execution order (`0`, `1`, `2`, ...).
- **Parallel Interrupt Map:** `Command(resume={interrupt_a.id: val_a, interrupt_b.id: val_b})` routes each response to the exact paused parallel task.
- **Replay Semantics:** On resume, the entire interrupted node executes again from its very first line.

## 5. How It Works Internally

### Single-Node Lifecycle
1. On first run, the node executes from line 1 until `interrupt(payload_0)` is called.
2. The task has no resume value at index `0`, so `interrupt()` raises `GraphInterrupt([Interrupt(value=payload_0, id=task_id)])`.
3. Pregel catches `GraphInterrupt`, stores the pending interrupt and checkpoint state under `thread_id`, and returns a dict with `"__interrupt__"`.
4. When the caller runs `graph.invoke(Command(resume=answer_0), config)`, Pregel loads the checkpoint and **re-runs the node from line 1**.
5. Reaching `interrupt(payload_0)` at index `0` now finds `answer_0` in the resume list, so `interrupt()` returns `answer_0` without raising.

### Multiple Sequential `interrupt()` Calls in One Node
Suppose a node calls `a = interrupt("Q1")` and then `b = interrupt("Q2")`:
- **Run 1:** Pauses at index `0` (`"Q1"`).
- **Run 2 (`Command(resume="A1")`):** Replays from line 1 → index `0` returns `"A1"` → proceeds to index `1` (`"Q2"`) → pauses at index `1`!
- **Run 3 (`Command(resume="A2")`):** Replays from line 1 → index `0` returns `"A1"` (cached!) → index `1` returns `"A2"` → finishes the node!

> **Critical rule:** The resume value returned for index `0` is matched strictly by **call order**. If a conditional branch skips the first `interrupt()` on replay, what used to be index `1` becomes index `0` and silently receives the wrong answer!

### Parallel Branch Interrupts
When two branches execute in the same super-step (e.g., `security_review` and `legal_review`) and *both* call `interrupt()`:
- `result["__interrupt__"]` and `state.interrupts` contain **two** `Interrupt` objects with distinct `.id` values.
- Resuming with a single scalar `Command(resume="ok")` is ambiguous when multiple interrupts are pending.
- Instead, pass a dictionary keyed by each interrupt's `.id`:
  ```python
  Command(resume={legal_id: {"approved": True}, security_id: {"approved": False}})
  ```

## 6. Architecture & Execution Flow

### Sequential Multi-Interrupt Replay

```mermaid
sequenceDiagram
    participant C as Caller
    participant G as Pregel Runtime
    participant N as Node (2 interrupts)

    C->>G: invoke(input, thread_id)
    G->>N: Run from line 1
    N-->>G: index 0: interrupt("Step 1") -> PAUSE
    G-->>C: __interrupt__ = ["Step 1"]

    C->>G: invoke(Command(resume="A1"), thread_id)
    G->>N: Replay from line 1
    Note over N: index 0 returns cached "A1"
    N-->>G: index 1: interrupt("Step 2") -> PAUSE
    G-->>C: __interrupt__ = ["Step 2"]

    C->>G: invoke(Command(resume="A2"), thread_id)
    G->>N: Replay from line 1
    Note over N: index 0 -> "A1", index 1 -> "A2"
    N-->>G: Return state update -> END
```

### Parallel Fan-Out Interrupts

```mermaid
flowchart TD
    S([START]) --> P[prepare_release]
    P --> L[legal_review: interrupt]
    P --> SEC[security_review: interrupt]
    L -.->|"id_L"| H[Reviewers]
    SEC -.->|"id_S"| H
    H -.->|"Command(resume={id_L: ..., id_S: ...})"| L
    H -.-> SEC
    L --> J[finalize_release]
    SEC --> J
    J --> E([END])
```

## 7. Important APIs, Classes, Methods & Parameters

| API | Module | Key Details |
| :--- | :--- | :--- |
| `interrupt(value: Any) -> Any` | `langgraph.types` | `value` must be JSON-serializable. Returns resume value on replay. |
| `Command(resume=value)` | `langgraph.types` | Pass scalar/dict for a single pending interrupt, or `{interrupt.id: val}` for multiple parallel interrupts. |
| `Interrupt` | `langgraph.types` | Fields: `.id` (str), `.value` (Any). |
| `graph.get_state(config).interrupts` | `StateSnapshot` | Tuple of currently pending `Interrupt` objects. |
| `compile(interrupt_before=[...])` | `StateGraph` | Static breakpoint *before* listed nodes run. |
| `compile(interrupt_after=[...])` | `StateGraph` | Static breakpoint *after* listed nodes complete. |
| `graph.invoke(None, config)` | Compiled graph | Resumes static breakpoints (`interrupt_before`/`interrupt_after`). |

## 8. Syntax & Code Explanations

### Avoiding `except Exception:` Around `interrupt()`
```python
from langgraph.errors import GraphInterrupt
from langgraph.types import interrupt

def safe_node(state: dict) -> dict:
    try:
        answer = interrupt({"prompt": "Enter count"})
        return {"count": int(answer)}
    except GraphInterrupt:
        # Always let LangGraph's pause signal escape!
        raise
    except ValueError:
        return {"count": 0}
```
Better yet, keep `interrupt()` *outside* any `try/except` block and validate the returned value after `interrupt()` returns.

### Resuming Parallel Interrupts by ID
```python
snapshot = graph.get_state(config)
resume_map = {}
for intr in snapshot.interrupts:
    if intr.value["team"] == "legal":
        resume_map[intr.id] = {"approved": True}
    elif intr.value["team"] == "security":
        resume_map[intr.id] = {"approved": True}

final = graph.invoke(Command(resume=resume_map), config)
```

## 9. Step-by-Step Implementation

1. **Decide dynamic vs static:** Use `interrupt()` for all data-driven or user-facing pauses; reserve `interrupt_before`/`interrupt_after` for debugging or fixed manual inspection hooks.
2. **Design JSON-serializable payloads:** Plain dicts, lists, strings, ints, floats, booleans, and `None`.
3. **Separate side effects:** Put external calls either *after* all `interrupt()` calls in the node or in a downstream node.
4. **Preserve call order:** Keep sequential `interrupt()` calls unconditional and in fixed order; if branching is needed, split into separate nodes.
5. **Handle parallel branches via `intr.id`:** Always read `intr.id` from `result["__interrupt__"]` or `state.interrupts` rather than assuming list ordering.

## 10. Practical Example

See [code/01_interrupts.py](./code/01_interrupts.py), which demonstrates:
1. **Sequential multi-interrupts** inside one node (showing replay count and cached call-order matching).
2. **Parallel fan-out interrupts** across `legal_review` and `security_review` branches, resumed via `Command(resume={intr.id: ...})`.
3. **Static breakpoint comparison** (`interrupt_before=["notify"]`) resumed with `invoke(None, config)`.

## 11. Expected Output

> **Note:** Output below is *illustrative* (`langgraph` is not preinstalled in the audit environment).

```text
=== Part 1: Sequential multi-interrupt (call-order matching) ===
Pause 1: {'step': 1, 'prompt': 'Choose deployment environment (staging/prod).'}
Pause 2: {'step': 2, 'prompt': 'Confirm release tag for prod.'}
Completed sequential node | env=prod | tag=v2.4.0 | node_entries=3

=== Part 2: Parallel fan-out interrupts (keyed by interrupt.id) ===
Pending parallel interrupts: ['legal', 'security']
Final release decision: approved | approvals=['legal:approved', 'security:approved']

=== Part 3: Static breakpoint (interrupt_before) ===
Paused before: ('notify',)
After invoke(None): notified=True

All interrupts assertions passed.
```

## 12. Real-World Applications

- **Multi-step Onboarding Wizards:** Collecting missing tax ID, bank details, and compliance confirmation sequentially.
- **Parallel Release Sign-Offs:** Waiting on both Legal and Security reviewers before pushing a public release.
- **Interactive Debugging:** Using `interrupt_before=["execute_sql"]` in local dev to inspect generated queries before running them.
- **Subgraph Escalations:** Pausing deep inside a child subgraph while bubbling `__interrupt__` cleanly to the parent caller.

## 13. Advantages & Limitations

### Advantages
- Expressive runtime control over *when* and *with what data* to pause.
- Built-in support for sequential and parallel interrupts with durable checkpointing.
- Static breakpoints give zero-code pause hooks for testing and debugging.

### Limitations
- Positional matching for multiple `interrupt()` calls inside one node is sensitive to refactoring.
- Re-executing the whole node adds tiny CPU overhead before `interrupt()`—keep pre-interrupt code fast and pure.
- Non-deterministic values (e.g., `uuid4()`, `datetime.now()`) computed before `interrupt()` will differ across replays unless generated once and persisted in state (or wrapped in a `@task` for durable execution).

## 14. Common Mistakes & Troubleshooting

1. **Conditionally skipping an earlier `interrupt()`:** Changes index positions on replay, causing the wrong resume value to bind to later interrupts. *Fix:* Split into separate nodes connected by conditional edges.
2. **Wrapping `interrupt()` in `try/except Exception:`:** Swallows `GraphInterrupt` and breaks pausing. *Fix:* Place `interrupt()` outside `try/except` or explicitly re-raise `GraphInterrupt`.
3. **Side effects before `interrupt()`:** Emails, DB writes, or counter increments fire once per resume cycle. *Fix:* Move side effects after `interrupt()` or into a downstream node.
4. **Assuming parallel interrupt order:** Always map resume values by `intr.id`, never by list index `[0]` / `[1]`.
5. **Passing `Command(resume=...)` to a static breakpoint:** Static `interrupt_before`/`interrupt_after` breakpoints expect `invoke(None, config)`, not a dynamic resume payload (unless paired with `update_state`).
6. **Non-JSON-serializable payloads:** Custom Python objects or `datetime` objects may fail serialization depending on the checkpointer serializer—convert dates to ISO strings.

## 15. Best Practices

- Prefer **one logical `interrupt()` per node** whenever control flow branches afterward.
- Always check `result.get("__interrupt__")` (or `graph.get_state(config).interrupts`) to detect paused runs.
- Use `intr.id` explicitly for parallel interrupts and persist `intr.id -> role` mappings in your API layer.
- Never compute unseeded random IDs or side effects before `interrupt()`.
- Use static `interrupt_before`/`interrupt_after` for debugging; use dynamic `interrupt()` for product workflows.

## 16. Comparison with Related Concepts

| Feature | Dynamic `interrupt()` | Static `interrupt_before` / `interrupt_after` |
| :--- | :--- | :--- |
| Declared where? | Inside node Python code | In `builder.compile(...)` |
| Conditional at runtime? | Yes | No (always pauses at that node) |
| Custom payload surfaced? | Yes (`Interrupt.value`) | No |
| Resume input | `Command(resume=value)` | `graph.invoke(None, config)` |
| Multiple pauses in one node? | Yes (call-order matched) | No |
| Best use case | Production HITL & UI prompts | Debugging, quick inspection |

## 17. Key Takeaways

- Dynamic `interrupt()` pauses by raising `GraphInterrupt`, which Pregel catches and checkpoints.
- Resumed nodes always replay from line 1; multiple sequential `interrupt()` calls match by **execution order**.
- Parallel interrupts expose unique `.id` attributes and must be resumed via `Command(resume={id: value})`.
- Keep `interrupt()` outside broad `try/except` blocks and put side effects strictly after approval.

## 18. Interview Questions & Answers

1. **Q: Why does a node with two sequential `interrupt()` calls run three times?**
   **A:** Run 1 executes until the first `interrupt()` and pauses. Run 2 replays from line 1, gets the cached first resume value, hits the second `interrupt()`, and pauses. Run 3 replays from line 1, receives both cached resume values, and finishes the node.

2. **Q: What goes wrong if you guard the first of two `interrupt()` calls with `if some_changing_flag:`?**
   **A:** If `some_changing_flag` changes between pause and resume, the first `interrupt()` is skipped on replay. The second `interrupt()` shifts from index `1` to index `0` and silently receives the first resume value—causing subtle state corruption.

3. **Q: How do you safely resume two parallel branches that both hit `interrupt()`?**
   **A:** Read the pending `Interrupt` objects from `result["__interrupt__"]` or `graph.get_state(config).interrupts`, inspect each object's `.value` and `.id`, and invoke `Command(resume={id_1: val_1, id_2: val_2})`.

4. **Q: What happens if `interrupt()` is called inside a subgraph?**
   **A:** The interrupt propagates up through the parent graph as an entry in `__interrupt__` and `get_state(config).interrupts`, and resuming the parent graph with `Command(resume=...)` routes the value right back into the paused subgraph node.

5. **Q: When is `interrupt_before` still the right choice over `interrupt()`?**
   **A:** During local debugging or when you want a zero-modification compile-time hook to inspect or edit state (via `update_state()`) right before a sensitive node runs, without altering node source code.

## 19. Official Documentation & References

- [Interrupts Guide](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)

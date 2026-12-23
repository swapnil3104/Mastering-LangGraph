# Notes — Intermediate Exercises

> **Module:** `16 — Practice & Assessments` | **Lesson:** `02 — Intermediate Exercises`  
> **Runtime Target:** `langgraph >= 1.0.0`, `python >= 3.11`

---

## 1. Introduction

Intermediate exercises focus on the **concurrency, dynamic routing, and persistence primitives** that separate toy scripts from real LangGraph applications. Once multiple nodes execute in the same super-step—or across multiple invocations of the same conversation thread—merge semantics and checkpoint isolation become critical.

## 2. What Is the Concept?

This track drills four intermediate capabilities:

1. **Parallel Fan-Out / Fan-In** with custom reducers preventing write conflicts.
2. **Dynamic Map-Reduce (`Send`)** spawning a variable number of worker tasks at runtime.
3. **Combined Update + Routing (`Command`)** eliminating boilerplate conditional-edge pairs.
4. **Thread-Scoped Persistence (`InMemorySaver`)** enabling multi-turn memory and history inspection.

## 3. Why Is It Important?

Real AI pipelines rarely run strictly in sequence: you retrieve from multiple sources in parallel, summarize *N* documents dynamically with `Send`, jump to escalation nodes with `Command`, and remember user conversations across HTTP requests via `thread_id`.

## 4. Core Concepts and Terminology

| Term | Purpose | Key Invariant |
| :--- | :--- | :--- |
| **Fan-Out / Fan-In** | Branching to parallel nodes and joining downstream | Shared keys written concurrently MUST have reducers |
| **Custom Reducer** | Pure function `(existing, update) -> merged` | Should be deterministic and free of side effects |
| **`Send(node, payload)`** | Spawns one worker execution per item at runtime | Worker payload can use a narrower worker state schema |
| **`Command(update, goto)`** | Returns state delta + next node atomically | Annotate return type `Command[Literal[...]]` for graphs |
| **Checkpointer** | Saves snapshot per super-step keyed by `thread_id` | Always pass `config={"configurable": {"thread_id": ...}}` |

## 5. How It Works Internally

- **Parallel super-step:** All nodes fanned out from the same parent run concurrently in one Pregel super-step. When they finish, LangGraph feeds each node's delta into the target channel's reducer sequentially before triggering the join node.
- **`Send` dispatch:** Returning `[Send("worker", {"item": x}) for x in items]` enqueues dynamic tasks targeting `"worker"` with private payloads; results merge back into the parent graph's reducer-backed fields.
- **Checkpointing:** `InMemorySaver` stores checkpoints keyed by `(thread_id, checkpoint_ns, checkpoint_id)`. Different `thread_id` values never share state.

## 6. Architecture and Execution Flow

```mermaid
flowchart LR
    S(["START"]) --> D["dispatch (Send per item)"]
    D --> W1["worker (item 1)"]
    D --> W2["worker (item 2)"]
    D --> W3["worker (item N)"]
    W1 --> R["reduce_results"]
    W2 --> R
    W3 --> R
    R --> E(["END"])
```

## 7. Important APIs, Classes, Methods, and Parameters

| API | Module | Role |
| :--- | :--- | :--- |
| `Send(node, arg)` | `langgraph.types` | Dynamic map-reduce worker spawn |
| `Command(update=..., goto=...)` | `langgraph.types` | Atomic state patch + dynamic jump |
| `InMemorySaver()` | `langgraph.checkpoint.memory` | In-memory thread checkpointer for dev/tests |
| `app.get_state(config)` | `CompiledStateGraph` | Retrieve latest checkpoint snapshot |
| `app.get_state_history(config)` | `CompiledStateGraph` | Iterate prior snapshots newest-first |

## 8. Syntax and Code Explanations

```python
def merge_unique(left: list[str], right: list[str]) -> list[str]:
    """Preserve insertion order while deduplicating concurrent branch writes."""
    return list(dict.fromkeys([*left, *right]))
```

Notice why `merge_unique` beats `operator.add` when parallel branches may discover the same tag: it stays idempotent under retries and fan-in.

## 9. Step-by-Step Implementation

1. Design a state schema distinguishing single-writer fields from reducer-backed fan-in fields.
2. Implement a `fan_out` routing function returning `list[Send]` for variable-length inputs.
3. Implement a `Command`-returning triage node for concise update+route logic.
4. Compile a multi-turn graph with `InMemorySaver()` and verify cross-thread isolation.

## 10. Practical Examples

See [`code/01_intermediate_solutions.py`](./code/01_intermediate_solutions.py) for runnable offline implementations of:
1. **Parallel Fan-Out / Fan-In with Deduplicating Reducer**
2. **Dynamic Map-Reduce using `Send`**
3. **Checkpoint Persistence & Thread Isolation using `InMemorySaver`**

## 11. Expected Output

*Illustrative output (requires `langgraph >= 1.0.0` installed):*

```text
[Drill 1] Unique tags: ['python', 'langgraph', 'agents', 'async']
[Drill 2] Squares map-reduce: [1, 4, 9, 16] | sum=30
[Drill 3] Alice=['hi', 'follow-up'], Bob=['other'], Alice checkpoints>=2
All intermediate drills passed!
```

## 12. Real-World Applications

- Multi-source document enrichment (run SQL, vector search, and web search in parallel).
- Batch report generation (fan out one `Send` summarizer per chapter, then synthesize).
- Multi-tenant chat assistants isolating each customer conversation by `thread_id`.

## 13. Advantages and Limitations

- **Advantages:** Lower latency via parallelism, cleaner routing with `Command`, reproducible debugging with checkpoints.
- **Limitations:** `InMemorySaver` loses state on process restart—switch to SQLite/Postgres in production.

## 14. Common Mistakes and Troubleshooting

- **`InvalidUpdateError` on fan-in:** Two parallel nodes wrote to an unannotated key. Add a reducer or split into distinct keys.
- **Missing `destinations` on `Command`:** Mermaid export hides dynamic jumps unless you annotate `Command[Literal["a", "b"]]` or pass `destinations=("a", "b")`.
- **Leaking state across tests:** Reusing `"thread-1"` across test cases accumulates old messages. Generate a fresh UUID per test.

## 15. Best Practices

- Keep reducers pure and side-effect free (no I/O, no mutation of `left`/`right`).
- Guard `Send` lists when input collections are empty (route directly to the reducer/END node).
- Always pair `checkpointer=` with unique `thread_id` values.

## 16. Comparison with Related Concepts

| Mechanism | Known Targets at Compile Time? | Can Carry Per-Worker Payload? | Best Fit |
| :--- | :---: | :---: | :--- |
| Static fan-out (`add_edge`) | Yes | No | Fixed parallel checks |
| `add_conditional_edges` + `Send` | No (dynamic count) | Yes | Map-reduce over variable lists |
| `Command(update, goto)` | Via `Literal` / `destinations` | Updates shared state | Agent handoffs & triage nodes |

## 17. Key Takeaways

- Parallel writes require **reducers**; variable fan-out uses **`Send`**.
- **`Command`** replaces redundant update-then-route pairs.
- Checkpointing gives every thread isolated, inspectable state snapshots.

## 18. Interview Questions and Answers

1. **Q: How does `Send` differ from returning a list of node names from a conditional edge?**  
   **A:** Returning node names invokes each target once with the *same* parent state; `Send(node, payload)` can invoke the same node *N* times with distinct per-worker payloads.
2. **Q: Why must reducers avoid mutating `left` in place?**  
   **A:** In-place mutation corrupts prior checkpoint snapshots and breaks time-travel replay. Return a new list/dict instead.
3. **Q: What happens when a graph with `InMemorySaver` is invoked without `thread_id`?**  
   **A:** LangGraph raises a `ValueError` requiring `configurable.thread_id`.
4. **Q: When should you prefer `Command` over `add_conditional_edges`?**  
   **A:** When a node needs to both update state and choose the next destination in one cohesive step—especially in agent handoff or supervisor nodes.
5. **Q: How do you inspect previous checkpoint states for a thread?**  
   **A:** Call `list(app.get_state_history(config))`, which returns `StateSnapshot` objects ordered newest-first.

## 19. Official Documentation and References

- [Use the Graph API — Parallelism, `Send`, `Command`](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence & Checkpointers](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Add Memory](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph GitHub](https://github.com/langchain-ai/langgraph)

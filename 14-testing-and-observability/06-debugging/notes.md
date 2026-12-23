# Notes — Debugging

> Module: **14 — Testing & Observability** | Lesson: **06 — Debugging**

## 1. Introduction

When a cyclic LangGraph workflow produces an unexpected final output, reading only the final state rarely tells you **when** or **why** things went wrong. Did a node overwrite a key instead of appending? Did a router take the wrong branch on step 3? LangGraph ships with native **debug streaming** and **time-travel checkpoint inspection** so you can inspect every step, replay from any snapshot, and fork alternate executions without re-running expensive upstream work.

## 2. What Is the Concept

LangGraph debugging combines three built-in mechanisms:
1. **`stream_mode="debug"`:** Emits structured `"task"` and `"task_result"` events (with inputs, outputs, triggers, and step numbers) for every node execution.
2. **State inspection (`get_state`, `get_state_history`):** Reads the current or historical `StateSnapshot` objects stored by the checkpointer.
3. **Time-travel replay & forking (`update_state` + `invoke(None, config=...)`):** Re-executes from an earlier checkpoint—either identically (replay) or with a modified state patch (fork)—creating a brand-new branch without erasing the original history.

## 3. Why It Is Important

- **Replaces noisy `print()` debugging:** Inspect full structured state transitions without littering node functions with temporary log statements.
- **Saves time & API cost:** Fork right before a buggy downstream node instead of re-running slow upstream retrieval or LLM steps.
- **Reproduces non-obvious state bugs:** Step back through `get_state_history` to see the exact super-step where state drifted.
- **Turns incidents into tests:** Once isolated, a bad snapshot's inputs become a permanent unit or integration regression test.

## 4. Core Concepts & Terminology

- **`stream_mode="debug"`:** Most verbose LangGraph stream mode; emits `checkpoint`, `task`, and `task_result` payloads.
- **`StateSnapshot`:** Snapshot returned by `get_state` / `get_state_history` exposing:
  - `.values` — state dictionary at that moment
  - `.next` — tuple of node names scheduled to execute next (empty tuple if finished)
  - `.config` — `RunnableConfig` containing both `thread_id` and exact `checkpoint_id`
  - `.metadata` — step count, source (`input`, `loop`, `update`), and writes
  - `.parent_config` — link to the immediately preceding checkpoint
- **Replay:** Passing a historical `snapshot.config` to `graph.invoke(None, config=snapshot.config)` to re-run from that point.
- **Fork:** Calling `fork_cfg = graph.update_state(snapshot.config, patch)` and then `graph.invoke(None, config=fork_cfg)` to explore a "what if?" branch non-destructively.

## 5. How It Works Internally

Checkpointers store an **immutable linked list (DAG)** of checkpoints per `thread_id`. Each checkpoint points to its `parent_config`.
- `get_state_history(config)` yields snapshots **newest to oldest**.
- Calling `update_state(pre_draft_snapshot.config, {"tone": "executive"})` does **not** mutate `pre_draft_snapshot`; it appends a *new* checkpoint whose parent is `pre_draft_snapshot` and returns the new `fork_config` pointing to that branch tip.
- Invoking `graph.invoke(None, config=fork_config)` resumes from `next` along the newly created branch, leaving the original timeline untouched for side-by-side comparison.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    C0["Checkpoint 0: START"] --> C1["Checkpoint 1: create_outline complete\nnext = ('write_draft',)"]
    C1 --> C2["Checkpoint 2 (Original): draft casual"]
    C1 -. "update_state(C1.config, tone='executive')" .-> C1F["Checkpoint 1b (Forked): tone='executive'"]
    C1F --> C2F["Checkpoint 2b (Forked): draft executive"]
    HIST["get_state_history(thread_id)"] -. "newest to oldest" .-> C2F
    HIST -. "original lineage intact" .-> C2
```

## 7. Important APIs / Classes / Methods / Parameters

| API / Method | Module / Class | Purpose |
| :--- | :--- | :--- |
| `graph.stream(input, config, stream_mode="debug")` | `CompiledStateGraph` | Yields granular `task`, `task_result`, and `checkpoint` events. |
| `graph.get_state(config)` | `CompiledStateGraph` | Fetches latest `StateSnapshot` (or specific `checkpoint_id`). |
| `graph.get_state_history(config)` | `CompiledStateGraph` | Iterates all checkpoints for a `thread_id`, newest first. |
| `graph.update_state(config, values, as_node=...)` | `CompiledStateGraph` | Creates a forked checkpoint applying `values` through reducers. |
| `graph.invoke(None, config=fork_config)` | `CompiledStateGraph` | Resumes execution from a historical or forked checkpoint. |
| `InMemorySaver` | `langgraph.checkpoint.memory` | Stores full checkpoint lineage locally for offline debugging. |

## 8. Syntax & Code Explanations

```python
history = list(graph.get_state_history(config))
pre_draft_snapshot = next(snap for snap in history if snap.next == ("write_draft",))

fork_config = graph.update_state(pre_draft_snapshot.config, {"tone": "executive"})
forked_result = graph.invoke(None, config=fork_config)
```

Passing `None` as the first argument to `graph.invoke(None, config=fork_config)` tells LangGraph *not* to inject new `START` input, but instead to continue directly from `pre_draft_snapshot.next` (`"write_draft"`).

## 9. Step-by-Step Implementation

1. **Reproduce with `InMemorySaver`:** Wrap the failing input in a small local script with a deterministic `thread_id`.
2. **Stream with `stream_mode="debug"`:** Capture `task` and `task_result` events to spot unexpected inputs, missing keys, or skipped nodes.
3. **Walk `get_state_history(config)`:** Locate the last known-good snapshot immediately before state went wrong.
4. **Fork with `update_state`:** Patch the suspect field (e.g., `tone`, retrieved docs, or tool output) and call `invoke(None, config=fork_config)`.
5. **Confirm the fix & convert to regression test:** Once the forked run produces the expected output, codify the failing input in your `pytest` suite.

## 10. Practical Examples

See the complete runnable offline script at [code/01_debugging.py](./code/01_debugging.py). It demonstrates:
- `test_debug_stream_events`: verifies `stream_mode="debug"` yields `task` and `task_result` records.
- `test_time_travel_replay_and_fork`: locates the checkpoint with `snap.next == ("write_draft",)`, forks it with `tone="executive"`, resumes with `invoke(None, config=fork_config)`, and proves the original `"casual"` checkpoint remains intact.

```bash
pytest 14-testing-and-observability/06-debugging/code/01_debugging.py
```

## 11. Expected Output

*Illustrative Output (when executed in an environment with `langgraph>=1.0.0` installed):*

```text
PASS: test_debug_stream_events
PASS: test_time_travel_replay_and_fork
All 2 debugging checks passed.
```

## 12. Real-World Applications

- **Post-incident debugging:** Pull a customer's `thread_id` snapshot, inspect the exact step before failure, and verify a fix via fork.
- **Prompt iteration on multi-stage pipelines:** Fork at the checkpoint after an expensive RAG retrieval step to iterate on the synthesis prompt in seconds.
- **Manual remediation of stuck workflows:** Patch corrupted state and resume a paused production thread cleanly.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Full visibility into every super-step and state delta | Requires a checkpointer (`InMemorySaver` or durable DB) |
| Non-destructive branching keeps original history intact | Replaying nodes with *external side effects* can duplicate those effects |
| Built directly into `CompiledStateGraph` | History grows quickly on high-iteration loops (requires pruning policies in prod) |

## 14. Common Mistakes & Troubleshooting

- **Passing `input` instead of `None` when resuming a fork:** Calling `graph.invoke({"topic": "..."}, config=fork_config)` restarts from `START` rather than resuming from `next`! Always pass `None`.
- **Forgetting that `get_state_history` is newest-first:** Taking `history[0]` gives the *final* state (where `next == ()`). Filter by `snap.next` or inspect timestamps/steps.
- **Debugging without a checkpointer:** Calling `get_state_history` on a graph compiled without `checkpointer=...` raises a `ValueError`.
- **Confusing `stream_mode="values"` with `"debug"`:** `"values"` emits only the full merged state; `"debug"` emits task metadata, triggers, inputs, and results.

## 15. Best Practices

- Always use `stream_mode="debug"` first when diagnosing mysterious routing or missing-key bugs.
- Guard side-effectful nodes with idempotency keys before replaying or forking past them.
- Combine local time-travel debugging with LangSmith trace IDs (`metadata`) for seamless local-to-production correlation.
- Turn every resolved debugging session into an automated `pytest` regression case.

## 16. Comparison with Related Concepts

| Mechanism | Shows | Can Modify & Re-Run? | Best Use Case |
| :--- | :--- | :--- | :--- |
| **`stream_mode="values"`** | Full state after each step | No | UI state rendering |
| **`stream_mode="updates"`** | Partial delta per node | No | Trajectory assertions & progress logs |
| **`stream_mode="debug"`** | Tasks, inputs, results, checkpoints | No | Deep step-level diagnosis |
| **`get_state_history` + `update_state`** | Full immutable checkpoint DAG | Yes (replay/fork) | Root-cause analysis & what-if fixes |

## 17. Key Takeaways

- LangGraph stores checkpoints as an immutable DAG, enabling safe, non-destructive replay and forking.
- Use `stream_mode="debug"` to inspect `task` and `task_result` payloads without temporary `print()` hacks.
- Always pass `None` to `graph.invoke(None, config=fork_config)` when resuming from a forked checkpoint.

## 18. Interview Questions & Answers

1. **Q: How does time-travel forking differ from mutating state in place?**
   **A:** `update_state(snapshot.config, patch)` creates a *new* child checkpoint pointing back to `snapshot.config` and returns a new `fork_config`. The original downstream checkpoints remain unmodified so you can compare both timelines.
2. **Q: What order does `graph.get_state_history(config)` return snapshots in?**
   **A:** Reverse chronological order (newest checkpoint first, initial `START` checkpoint last).
3. **Q: Why must you pass `None` as the first argument to `graph.invoke(None, config=fork_config)`?**
   **A:** Passing a non-`None` input tells LangGraph to start a new run from `START`; passing `None` instructs it to resume execution from the pending `.next` node recorded in `fork_config`.
4. **Q: What is the danger of replaying a historical checkpoint in a workflow that writes to external APIs?**
   **A:** Any side-effectful node downstream of the chosen checkpoint will run again (e.g., sending a duplicate email or charge) unless guarded by idempotency keys or mocked during replay.
5. **Q: What extra insight does `stream_mode="debug"` provide over `stream_mode="updates"`?**
   **A:** `"updates"` emits only `{node_name: state_delta}`. `"debug"` emits structured `task`, `task_result`, and `checkpoint` events including task IDs, triggers, full inputs, returned outputs, and step metadata.

## 19. Official Documentation & References

- [LangGraph Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

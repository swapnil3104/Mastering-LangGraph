# Notes — Time Travel

> Module: **12 — Advanced LangGraph** | Subtopic: **11 — Time Travel**

---

## 1. Introduction

Debugging multi-step agent failures is notoriously painful when you only see the final wrong answer. Was the retrieval step bad? Did the planner pick the wrong tool? What *would* the agent have done if a human had corrected step 2? LangGraph's **time travel** turns every checkpointer-backed run into a versioned DAG of snapshots—just like `git` for agent execution—letting you inspect any step, replay forward, or fork a brand-new execution branch.

## 2. What Is the Concept

Time travel consists of three operations on a graph compiled with a **checkpointer**:

1. **Inspect History:** `list(graph.get_state_history(config))` lists every `StateSnapshot` for a `thread_id`, ordered **newest → oldest**, each uniquely addressed by `(thread_id, checkpoint_id)`.
2. **Replay:** Passing `graph.invoke(None, selected_snapshot.config)` re-executes all steps *after* that checkpoint using its exact saved state (note: steps *prior* to `selected_snapshot` are **not** re-run).
3. **Fork (Edit + Resume):** Calling `fork_config = graph.update_state(selected_snapshot.config, {"key": new_value}, as_node=...)` writes a **brand-new child checkpoint** branching off `selected_snapshot` *without deleting or modifying* the original timeline. Invoking `graph.invoke(None, fork_config)` executes downstream nodes along the new branch.

## 3. Why It Is Important

- **Root-Cause Debugging:** Pinpoint the exact superstep where reasoning diverged by inspecting `.values`, `.metadata["writes"]`, and `.next`.
- **Counterfactual "What-If" Exploration:** Test prompt or state adjustments from step 3 without paying to re-run expensive steps 1–2.
- **Human-in-the-Loop Correction:** Let operators fix a faulty intermediate draft/plan and re-run only the downstream stages.
- **Non-Destructive Auditability:** Original checkpoints remain preserved, showing both what originally happened *and* the forked correction.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`StateSnapshot`** | Object returned by `get_state` / `get_state_history` containing `.values`, `.next`, `.config`, `.parent_config`, `.metadata`, and `.tasks`. |
| **`checkpoint_id`** | Unique immutable ID of a single snapshot inside `config["configurable"]`. |
| **`parent_config`** | Pointer to the predecessor snapshot, forming a tree when branches fork. |
| **Replay** | `graph.invoke(None, old_snapshot.config)` — re-runs downstream steps from an existing state. |
| **Fork** | `new_cfg = graph.update_state(old_snapshot.config, values)` followed by `graph.invoke(None, new_cfg)`. |
| **`as_node`** | Optional parameter to `update_state` telling LangGraph which node should be treated as having produced the edit (controlling which `.next` node runs next). |

## 5. How It Works Internally

1. Every Pregel checkpoint stores its `checkpoint_id`, channel values/versions, and `parent_checkpoint_id`.
2. **History stays append-only.** Calling `update_state(old_cfg, patch)` does **not** overwrite the old checkpoint or erase later ones. It applies `patch` through the state reducers (unless wrapped in `Overwrite`) and appends a **new** checkpoint whose `parent_config` points to `old_cfg`.
3. Passing `fork_config` (which carries the *new* `checkpoint_id`) into `graph.invoke(None, fork_config)` instructs Pregel to load that specific fork tip and schedule whatever nodes are in `.next`.
4. Passing `None` as the input argument tells Pregel *"do not inject new start input; simply continue executing pending tasks from the loaded checkpoint."*

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    C0["step=0\n__start__"] --> C1["step=1\ndraft='initial'"]
    C1 --> C2["step=2 (Original)\nscore=40\nstatus='rejected'"]
    C2 --> C3["step=3 (Original END)"]
    C1 -. "update_state(C1.config,\n{'draft': 'refined'})" .-> C1F["step=2 (FORKED)\ndraft='refined'"]
    C1F --> C2F["step=3 (Forked)\nscore=95\nstatus='approved'"]
    C2F --> C3F["step=4 (Forked END)"]
```

## 7. Important APIs, Classes, Methods & Parameters

- **`graph.get_state_history(config, *, filter=None, before=None, limit=None)`**: Yields `StateSnapshot` objects newest → oldest.
- **`graph.get_state(config)`**: Fetches the latest snapshot (or a specific one if `checkpoint_id` is present in `config["configurable"]`).
- **`graph.update_state(config, values, as_node=None)`**:
  - Applies `values` via configured reducers (use `Overwrite(...)` to replace reducer-backed lists/dicts).
  - Returns a new `RunnableConfig` containing the newly created **`checkpoint_id`**.
  - `as_node`: Sets the virtual producer node so LangGraph computes the right successor edge(s).
- **`graph.invoke(None, config=fork_config)`** (or `stream(None, config=fork_config)`): Resumes/replays forward from that exact checkpoint.

## 8. Syntax & Code Explanations

```python
config = {"configurable": {"thread_id": "tt-demo-1"}}
original = graph.invoke({"topic": "LangGraph", "draft": "", "approved": False}, config=config)

# Find the snapshot right AFTER 'draft' ran (before 'review' executes)
history = list(graph.get_state_history(config))
before_review = next(s for s in history if s.next == ("review",))

# Fork a new timeline by editing 'draft' (original history remains untouched!)
fork_config = graph.update_state(
    before_review.config,
    {"draft": "verified polished draft"},
    as_node="draft_node",
)

# Pass input=None with fork_config to execute ONLY downstream nodes on the new branch
forked = graph.invoke(None, config=fork_config)
```

- Always use the **`fork_config` returned by `update_state`**, *not* `before_review.config`! Reusing `before_review.config` would replay the *unedited* state instead of your fork.
- If a node uses `runtime.context`, remember to pass `context=...` again on `graph.invoke(None, config=fork_config, context=ctx)`.

## 9. Step-by-Step Implementation

1. Compile the graph with a checkpointer (`InMemorySaver()` locally; Postgres in production).
2. Run the workflow once with a `thread_id` (and `durability="sync"` if you need guaranteed step history).
3. Inspect `list(graph.get_state_history(config))` and locate the target snapshot by `.next`, `.metadata["step"]`, or `.values`.
4. To **replay unchanged**: call `graph.invoke(None, target_snapshot.config)`.
5. To **fork with edits**: call `fork_cfg = graph.update_state(target_snapshot.config, patch, as_node=...)` and then `graph.invoke(None, fork_cfg)`.
6. Assert both that the forked branch produces the new result *and* that the original checkpoint snapshot still exists unchanged.

## 10. Practical Examples

See the complete offline runnable script at [`code/01_time_travel.py`](./code/01_time_travel.py), which demonstrates:

1. Running a 3-node review pipeline (`draft → review → finalize`) that initially gets `"rejected"`.
2. Walking `get_state_history` to inspect steps, `next` tuples, and `checkpoint_id`s.
3. Replaying directly from a historical checkpoint with `invoke(None, snap.config)`.
4. Forking the timeline via `update_state(..., as_node="draft")` to produce `"approved"` while verifying the original `"rejected"` checkpoint remains preserved in history.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== 1. Original Timeline ===
Original result: status=rejected | score=45 | draft='quick rough draft'

=== 2. Checkpoint History (newest -> oldest) ===
step= 3 | next=() | status='rejected'
step= 2 | next=('finalize',) | status='rejected'
step= 1 | next=('review',) | draft='quick rough draft'
step= 0 | next=('draft',) | draft=''
step=-1 | next=('__start__',) | draft=''

=== 3. Replay from step=1 (unchanged) ===
Replay result: status=rejected | score=45

=== 4. Fork from step=1 with edited draft ===
Forked result: status=approved | score=95 | draft='verified detailed draft with citations'
Original checkpoint still preserved in history: status='rejected'
All time travel assertions passed.
```

## 12. Real-World Applications

- **Agent Debugging & Eval Loops:** Replay production failures step-by-step and fork alternate prompts/tool outputs to verify fixes immediately.
- **Editorial / Research Workflows:** Allow users to rewind to an outline checkpoint, tweak two bullet points, and regenerate only downstream drafting.
- **What-If Financial / Policy Simulation:** Branch a single baseline analysis into optimistic, base, and conservative scenarios without recomputing data ingestion.
- **Incident Forensics:** Keep an immutable timeline proving exactly what state led to a historical action.

## 13. Advantages & Limitations

**Advantages**
- Built automatically into every checkpointer-backed graph—no extra logging framework needed.
- Non-destructive branching keeps full audit trails intact.
- Saves tokens and latency by replaying only *downstream* steps after the fork point.

**Limitations**
- Replaying nodes with **real-world side effects** (emails, payments, mutations) will re-execute them unless guarded by idempotency keys or mocked during debugging.
- Large checkpoint histories consume storage—configure retention/TTL policies in production databases.
- `runtime.context` is not stored in checkpoints, so callers must re-supply `context=` when replaying or forking.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Passing `original_config` instead of the `fork_config` returned by `update_state` | Runs latest state or unedited checkpoint instead of fork | Always capture and pass `fork_cfg = graph.update_state(...)`. |
| Passing a non-`None` input dict when replaying/forking | Restarts from `START` / injects new input instead of resuming | Pass `None` as the first argument: `graph.invoke(None, fork_cfg)`. |
| Calling `update_state` on a reducer-backed list expecting replacement | Appends instead of replacing | Wrap the new value in `Overwrite(new_list)`. |
| Replaying a step that triggers real emails/DB writes | Sends duplicate emails or corrupts production DB | Use idempotency keys, staging sandboxes, or mock side effects during replay. |
| Omitting `as_node` on ambiguous multi-branch checkpoints | Next node executes unexpectedly | Pass `as_node="<producer_node_name>"` explicitly when updating state. |

## 15. Best Practices

- **Use `as_node=` explicitly** whenever forking from graphs with conditional edges or parallel merges.
- **Treat historical checkpoints as immutable**; use time travel for controlled debugging/branching, never destructive mutation.
- **Guard external side effects** with idempotency keys or dry-run flags in `runtime.context` before replaying production threads.
- **Set retention policies** on production checkpointer tables so busy threads don't grow unboundedly.

## 16. Comparison with Related Concepts

| Operation | Input to `invoke()` | Modifies Existing Checkpoint? | Re-runs Downstream? |
| :--- | :--- | :---: | :---: |
| Fresh Run | `input_dict` | No (advances timeline) | All nodes |
| Resume after Crash | `None` + latest `config` | No | Only pending/failed nodes |
| Replay | `None` + old `checkpoint_id` | No (appends replay branch) | Nodes after old checkpoint |
| Fork | `None` + `fork_config` from `update_state` | No (creates new child branch) | Nodes after edited checkpoint |

## 17. Key Takeaways

1. `get_state_history(config)` lists immutable `StateSnapshot` entries ordered **newest → oldest**.
2. Replay with **`graph.invoke(None, old_snapshot.config)`**—always pass `None` as input.
3. Fork with **`fork_cfg = graph.update_state(old_snapshot.config, patch, as_node=...)`**, then `graph.invoke(None, fork_cfg)`.
4. Original checkpoints stay **completely intact** when forking.
5. Guard side effects before replaying, and re-supply `context=` if your graph uses `context_schema`.

## 18. Interview Questions & Answers

1. **Q: How do you fork execution from a historical checkpoint without destroying the original timeline?**
   **A:** Call `fork_cfg = graph.update_state(target_snapshot.config, patch, as_node=...)` to append a brand-new child checkpoint branching off `target_snapshot`, then run `graph.invoke(None, fork_cfg)`. Because checkpoints are append-only, the original branch remains preserved in history.

2. **Q: Why must you pass `None` as the input to `graph.invoke(None, fork_cfg)`?**
   **A:** Passing a dict injects new start-channel input into the graph. Passing `None` instructs Pregel to resume directly from the pending `.next` tasks stored in `fork_cfg`'s checkpoint.

3. **Q: What does the `as_node` parameter in `update_state(...)` do?**
   **A:** It tells LangGraph which node should be considered the writer of the state update so the Pregel engine knows which outgoing edges (and `.next` tasks) to trigger after the fork.

4. **Q: In what order does `get_state_history(config)` yield snapshots?**
   **A:** Reverse chronological order (**newest → oldest**), so index `0` is the latest state (identical to `get_state(config)`).

5. **Q: What is the main operational risk of replaying a production thread?**
   **A:** Downstream nodes that perform non-idempotent side effects (sending emails, billing, updating external tickets) will execute again unless protected by idempotency keys or dry-run/staging mocks.

## 19. Official Documentation & References

- [Use Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

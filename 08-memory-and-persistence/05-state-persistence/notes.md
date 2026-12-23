# Notes — State Persistence

> Module: **08 — Memory & Persistence** | Topic: **05 — State Persistence**

## 1. Introduction

Traditional workflow logs tell you *what* happened after a bug occurs. LangGraph's **state persistence** goes further: it lets you pause, rewind to any prior superstep, **replay** execution from that exact snapshot, or **fork** a brand-new branch with modified state—without destroying the original history.

## 2. What Is the Concept?

Because every checkpoint is immutable and linked to its parent via `parent_config`, a thread's state history forms a **directed tree** (not just a linear overwrite). Three high-level operations unlock time-travel workflows:

1. **Inspect:** `get_state(config)` (latest) and `get_state_history(config)` (newest-first iterator).
2. **Replay:** `graph.invoke(None, past_config)` re-runs nodes *after* `checkpoint_id` while loading prior state verbatim.
3. **Fork:** `graph.update_state(past_config, values, as_node=...)` creates a *new* child checkpoint branching off `past_config` and returns `fork_config`, which you pass to `graph.invoke(None, fork_config)`.

## 3. Why It Is Important

- **Root-cause debugging:** Re-run only the failing node with identical inputs instead of re-executing expensive upstream LLM calls.
- **Human-in-the-loop correction:** Edit a bad tool argument or draft outline mid-workflow and continue cleanly.
- **Counterfactual exploration:** Compare multiple prompt strategies or decisions starting from the exact same checkpoint.
- **Non-destructive auditing:** Original execution branches remain intact for compliance review.

## 4. Core Concepts & Terminology

| Term | Description |
| :--- | :--- |
| **`StateSnapshot`** | Object with `.values`, `.next`, `.config`, `.metadata`, `.created_at`, `.parent_config`, and `.tasks`. |
| **Replay** | Re-executing downstream nodes from a saved `checkpoint_id` by passing `None` as input. |
| **Fork** | Writing a modified state checkpoint branching from an existing `checkpoint_id` via `update_state()`. |
| **`as_node`** | Optional parameter telling `update_state()` which node's transition/edge context applies to the update. |
| **Durability Mode** | Controls *when* checkpoints flush (e.g., synchronously every step, asynchronously in background, or on graph exit). |

## 5. How It Works Internally

1. When you call `graph.invoke(None, past_config)` with a `checkpoint_id` inside `past_config["configurable"]`, LangGraph loads that historical snapshot *instead of* the thread head.
2. Any nodes before that checkpoint do **not** re-run; only `snapshot.next` and subsequent nodes execute, producing new checkpoints chained under `past_config`.
3. When you call `graph.update_state(past_config, values, as_node="create_outline")`, LangGraph runs each channel's reducer against the snapshot's values, saves a brand-new checkpoint whose `parent_config` is `past_config`, sets `next` to the nodes that follow `as_node`, and returns the new `fork_config`.
4. Passing `fork_config` to `graph.invoke(None, fork_config)` resumes strictly along the new fork while the original head remains reachable in `get_state_history(base_config)`.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    C0["CP #0<br/>input topic"] --> C1["CP #1<br/>after create_outline<br/>next=('write_draft',)"]
    C1 --> C2["CP #2 (Original)<br/>draft: LangGraph Checkpointers"]
    C1 -->|"update_state(..., as_node='create_outline')"| C3["CP #3 (Fork)<br/>modified outline"]
    C3 -->|"invoke(None, fork_config)"| C4["CP #4 (Fork Result)<br/>draft: Time-Travel Debugging"]
```

## 7. Important APIs, Classes, Methods & Parameters

| Method | Key Parameters | Return Value |
| :--- | :--- | :--- |
| `graph.get_state(config, *, subgraphs=False)` | `config` (with `thread_id`, optional `checkpoint_id`) | `StateSnapshot` |
| `graph.get_state_history(config, *, filter=None, before=None, limit=None)` | Pagination & metadata filter options | `Iterator[StateSnapshot]` (newest-first) |
| `graph.update_state(config, values, as_node=None)` | Target config, partial update dict, optional node name | `RunnableConfig` pointing to the new fork checkpoint |
| `graph.invoke(None, config)` | `None` input resumes/replays from `config`'s checkpoint | Final state dict |

## 8. Syntax & Code Explanations

```python
base_config = {"configurable": {"thread_id": "article-42"}}
history = list(graph.get_state_history(base_config))

# Select snapshot right before `write_draft` runs
before_draft = next(s for s in history if s.next == ("write_draft",))

# Replay (no state change)
replayed = graph.invoke(None, config=before_draft.config)

# Fork (modify state as if produced by `create_outline`)
fork_config = graph.update_state(
    before_draft.config,
    values={"outline": "Outline[Time-Travel Debugging]: Replay -> Fork -> Audit"},
    as_node="create_outline",
)
forked = graph.invoke(None, config=fork_config)
```

Passing `None` as the first argument to `invoke()` is the key signal meaning *"resume from the checkpoint—do not treat input as a new user turn."*

## 9. Step-by-Step Implementation

1. Compile the graph with a checkpointer (`InMemorySaver`, `SqliteSaver`, or `PostgresSaver`).
2. Execute the initial run with `base_config = {"configurable": {"thread_id": "..."}}`.
3. Call `list(graph.get_state_history(base_config))` and locate the target snapshot (by `step`, `checkpoint_id`, or `snap.next`).
4. Replay with `graph.invoke(None, config=target.config)`.
5. Fork with `fork_config = graph.update_state(target.config, values=..., as_node=...)` and execute `graph.invoke(None, config=fork_config)`.
6. Assert the original `checkpoint_id` still exists in `get_state_history(base_config)`.

## 10. Practical Example

See [`code/01_state_persistence.py`](./code/01_state_persistence.py). It drafts an article about `"LangGraph Checkpointers"`, replays right before `write_draft`, forks `outline` to `"Time-Travel Debugging"`, and verifies that the original checkpoint ID remains preserved in immutable history.

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in this audit environment; output below illustrates execution under `langgraph>=1.0.0`.

```text
Original draft: DRAFT BASED ON :: Outline[LangGraph Checkpointers]: Intro -> Mechanics -> Best Practices
Found checkpoint before write_draft: 1ef9a512-34ab-6c78-90de-112233445566
Forked draft:   DRAFT BASED ON :: Outline[Time-Travel Debugging]: Replay -> Fork -> Audit
State persistence and time-travel assertions passed.
```

## 12. Real-World Applications

- **Human-in-the-loop editing:** Reviewers adjust a draft SQL query or email before sending.
- **Debugging non-deterministic LLM failures:** Replay the exact prompt/state where a parser broke.
- **Scenario branching:** Compare cost/quality outcomes when switching an intermediate plan.
- **Compliance snapshots:** Prove what exact data an agent saw at every decision point.

## 13. Advantages & Limitations

**Advantages**
- Non-destructive branching keeps full audit lineage intact.
- Saves API cost by skipping upstream nodes during replay.
- Applies state reducers automatically during `update_state()`.

**Limitations**
- External side effects (sent emails, DB mutations, charges) are **not** rolled back when you rewind—nodes executed during replay/fork will run again unless guarded/idempotent.
- Changes written to a `BaseStore` are *not* versioned inside checkpoint history.
- Long-lived threads with many forks consume extra storage unless pruned.

## 14. Common Mistakes & Troubleshooting

- **Passing `{"topic": ...}` instead of `None` when resuming a fork:** Starts a new input superstep instead of resuming from `snapshot.next`.
- **Ignoring the return value of `update_state()`:** If you subsequently call `graph.invoke(None, before_draft.config)` instead of `fork_config`, you replay the *old* snapshot rather than the new fork!
- **Forgetting `as_node` in ambiguous states:** In parallel branches or custom edits, explicitly pass `as_node="..."` so LangGraph routes to the exact next node.
- **Re-triggering non-idempotent side effects during replay:** Guard external API calls with idempotency keys.

## 15. Best Practices

- Always capture and use the `RunnableConfig` returned by `graph.update_state(...)`.
- Specify `as_node` whenever updating state from outside normal execution or after parallel branches.
- Pair time travel with idempotent tool implementations for safe retries and replays.
- Choose durability mode thoughtfully: synchronous persistence per step when crash safety is critical; lighter modes only when throughput outweighs step-level recovery.

## 16. Comparison with Related Concepts

| Operation | Mutates Original History? | Re-runs Upstream Nodes? | Primary Use Case |
| :--- | :--- | :--- | :--- |
| **Normal `invoke(input, cfg)`** | No (appends to head) | Starts from `START` | New user turn |
| **Replay `invoke(None, past_cfg)`** | No (adds child branch) | No | Debugging / retry |
| **Fork `update_state` + `invoke(None, fork_cfg)`** | No (adds edited branch) | No | Human edit / what-if branching |

## 17. Key Takeaways

- LangGraph state history is an **append-only tree** of `StateSnapshot` objects.
- **Replay** = `invoke(None, past_config)`.
- **Fork** = `fork_cfg = update_state(past_config, values, as_node=...)` followed by `invoke(None, fork_cfg)`.
- Always protect external side effects with idempotency keys when replaying.

## 18. Interview Questions & Answers

1. **Q: Why must you pass `None` to `graph.invoke(None, fork_config)` after calling `update_state()`?**  
   **A:** Passing `None` tells LangGraph to resume execution from the pending `next` nodes recorded in `fork_config` instead of starting a brand-new input cycle at `START`.

2. **Q: Does `update_state()` overwrite or erase the original checkpoint?**  
   **A:** No. Checkpoints are immutable. `update_state()` inserts a new child checkpoint linked via `parent_config`, leaving the original branch intact.

3. **Q: When is the `as_node` parameter needed in `update_state()`?**  
   **A:** When LangGraph needs to know which node's outgoing edges and context should govern the update—especially after parallel fan-outs, when editing the end of a graph, or for explicit clarity.

4. **Q: What happens if a node sends a Slack message and you replay from a checkpoint before that node?**  
   **A:** The Slack message will be sent a second time unless the tool/node enforces idempotency keys or checks an external deduplication record.

5. **Q: What is the difference between `get_state(config)` and `get_state_history(config)`?**  
   **A:** `get_state()` returns a single `StateSnapshot` (the head, or the specific `checkpoint_id` in `config`). `get_state_history()` returns an iterator over all historical snapshots for the thread, newest-first.

## 19. Official Documentation & References

- [LangGraph Time Travel Guide](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

# Notes — Checkpointing

> Module: **08 — Memory & Persistence** | Topic: **03 — Checkpointing**

## 1. Introduction

**Checkpointing** is the durability engine beneath LangGraph. Every feature that makes agent workflows reliable—multi-turn memory, crash recovery, human-in-the-loop interrupts, and time-travel debugging—depends on LangGraph saving a consistent snapshot after each execution wave.

## 2. What Is the Concept?

A **checkpoint** is an immutable snapshot of a graph's state committed at every **superstep** boundary by a `BaseCheckpointSaver`. Rather than overwriting a single mutable row, the checkpointer appends a new record carrying a unique `checkpoint_id` and pointing back to `parent_config`.

LangGraph ships a pluggable checkpointer interface:
- **`InMemorySaver`** (`langgraph-checkpoint` built-in): fast RAM dictionary for tests/dev.
- **`SqliteSaver` / `AsyncSqliteSaver`** (`langgraph-checkpoint-sqlite`): single-file durable storage for local apps and small demos.
- **`PostgresSaver` / `AsyncPostgresSaver`** (`langgraph-checkpoint-postgres`): ACID, concurrent, multi-replica production persistence.

## 3. Why It Is Important

- **Crash recovery with partial progress:** If node B fails in a parallel fan-out where node A already succeeded, **pending writes** ensure node A does not re-execute on retry.
- **Zero-loss interrupts:** Human-in-the-loop pauses serialize the exact node pointer (`next`) and state values so execution resumes cleanly hours or days later.
- **Reproducible debugging:** Every transition is recorded with metadata (`source`, `step`, `writes`, `created_at`).
- **Environment portability:** Swap dev, CI, and prod backends without changing a single line of node logic.

## 4. Core Concepts & Terminology

| Term | Description |
| :--- | :--- |
| **Superstep** | One Pregel execution round where all scheduled nodes execute logically in parallel and commit updates together. |
| **`checkpoint_id`** | Monotonic unique identifier (UUID6-style) assigned to each saved snapshot. |
| **`parent_config`** | Config pointing to the immediately preceding checkpoint, forming a directed lineage graph (tree when forked). |
| **`channel_values`** | Serialized snapshot of every state channel at that superstep. |
| **`channel_versions` / `versions_seen`** | Version counters determining which nodes need to run next. |
| **`pending_writes`** | Intermediate writes captured from completed tasks before a failing sibling task aborts the superstep. |
| **`StateSnapshot`** | High-level object returned by `get_state()` / `get_state_history()`. |

## 5. How It Works Internally

1. **Input step (`step = -1` / initial `step = 0`):** LangGraph persists the initial checkpoint when input enters the graph.
2. **Task execution:** All ready nodes run within the superstep. Each task writes its output to `put_writes` (stored as `pending_writes`).
3. **Commit:** Once the superstep finishes, LangGraph applies reducers to produce updated `channel_values`, increments `channel_versions`, computes the next scheduled nodes, and calls `put()` to write the new checkpoint.
4. **Failure handling:** If one parallel node raises an exception, sibling nodes' completed writes remain in `pending_writes`. Re-invoking with `None` skips already-succeeded siblings and retries only the failed node.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    S0["CP #0<br/>next=('clean',)<br/>parent=None"] --> S1["CP #1<br/>after clean<br/>next=('count',)"]
    S1 --> S2["CP #2<br/>after count<br/>next=('summarize',)"]
    S2 --> S3["CP #3<br/>after summarize<br/>next=()"]
    subgraph Backend["BaseCheckpointSaver"]
        IM["InMemorySaver"]
        SQ["SqliteSaver"]
        PG["PostgresSaver"]
    end
    S3 -.-> Backend
```

## 7. Important APIs, Classes, Methods & Parameters

| Backend / Method | Package | Key Usage |
| :--- | :--- | :--- |
| `InMemorySaver()` | `langgraph.checkpoint.memory` | Zero setup; lost on process exit. |
| `SqliteSaver.from_conn_string(path)` | `langgraph.checkpoint.sqlite` | Context manager; pass `":memory:"` or `"graph.db"`. |
| `AsyncSqliteSaver.from_conn_string(path)` | `langgraph.checkpoint.sqlite.aio` | Async counterpart for `ainvoke()` / `astream()`. |
| `PostgresSaver.from_conn_string(uri)` | `langgraph.checkpoint.postgres` | Call `checkpointer.setup()` on first run to migrate schema. |
| `AsyncPostgresSaver.from_conn_string(uri)` | `langgraph.checkpoint.postgres.aio` | Async pool-friendly Postgres saver (`await checkpointer.setup()`). |
| `graph.get_state(config)` | `CompiledStateGraph` | Returns latest `StateSnapshot`. |
| `graph.get_state_history(config, limit=...)` | `CompiledStateGraph` | Iterates snapshots newest-first. |
| `checkpointer.delete_thread(thread_id)` | `BaseCheckpointSaver` | Removes all checkpoints for a thread. |

## 8. Syntax & Code Explanations

```python
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.postgres import PostgresSaver

# 1. Dev / unit tests
dev_cp = InMemorySaver()

# 2. Local durable demo
with SqliteSaver.from_conn_string("checkpoints.db") as sqlite_cp:
    graph = builder.compile(checkpointer=sqlite_cp)

# 3. Production (call setup() once during startup/migration)
with PostgresSaver.from_conn_string("postgresql://user:pass@localhost/db") as pg_cp:
    pg_cp.setup()
    graph = builder.compile(checkpointer=pg_cp)
```

Notice that `compile(checkpointer=...)` is identical across all three backends.

## 9. Step-by-Step Implementation

1. Define a typed `StateGraph` with JSON/msgpack-serializable fields.
2. Write a factory `build_pipeline(checkpointer: BaseCheckpointSaver)` so tests inject `InMemorySaver` and production injects `PostgresSaver`.
3. Compile the graph with `checkpointer`.
4. Invoke with `config={"configurable": {"thread_id": "job-001"}}`.
5. Call `list(graph.get_state_history(config))` to verify snapshot ordering (newest-first) and intact `parent_config` linkage.

## 10. Practical Example

See [`code/01_checkpointing.py`](./code/01_checkpointing.py). It runs a three-step deterministic pipeline (`clean` → `count` → `summarize`), prints every captured snapshot (`step`, `cp_id`, `parent`, `next`), and asserts the parent-child linked list has zero broken links.

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in this audit environment; output below illustrates execution under `langgraph>=1.0.0`.

```text
Final result: 'langgraph checkpointing rocks' (3 words)
Captured 5 checkpoints:
  [0] step=3 cp_id=1ef9a4d2... parent=1ef9a4c9... next=() word_count=3
  [1] step=2 cp_id=1ef9a4c9... parent=1ef9a4bf... next=('summarize',) word_count=3
  [2] step=1 cp_id=1ef9a4bf... parent=1ef9a4b5... next=('count',) word_count=0
  [3] step=0 cp_id=1ef9a4b5... parent=1ef9a4aa... next=('clean',) word_count=0
  [4] step=-1 cp_id=1ef9a4aa... parent=None next=('__start__',) word_count=None
Checkpointing assertions passed.
```

## 12. Real-World Applications

- **Long-running ETL / research pipelines** resuming safely after API rate limits or pod restarts.
- **Multi-stage compliance workflows** preserving immutable execution snapshots for audits.
- **A/B prompt evaluation** comparing branches forked from an identical historical checkpoint.
- **Agent playgrounds** letting engineers step backward through every tool call.

## 13. Advantages & Limitations

**Advantages**
- Automatic, transparent persistence after every superstep.
- `pending_writes` prevent duplicating side-effectful sibling work on failure.
- Consistent `BaseCheckpointSaver` contract across memory, SQLite, and Postgres.

**Limitations**
- Every superstep writes a full checkpoint record—very large state payloads (e.g., megabyte PDFs/images) bloat database storage quickly.
- Sync savers cannot be used directly with `ainvoke()`/`astream()` in async servers (use `AsyncSqliteSaver` / `AsyncPostgresSaver`).
- `SqliteSaver` is not designed for heavy concurrent multi-process writes.

## 14. Common Mistakes & Troubleshooting

- **Forgetting `checkpointer.setup()` on Postgres:** Causes missing-table errors on first `invoke()`.
- **Exiting the `with ...from_conn_string()` block too early:** Closes the DB connection before the graph runs; keep the context manager open around the graph's lifetime.
- **Using sync `SqliteSaver` inside FastAPI `async def`:** Switch to `AsyncSqliteSaver` or `AsyncPostgresSaver`.
- **Storing large blobs inside state:** Save files to object storage (S3/GCS) and store only lightweight URIs/IDs in state.

## 15. Best Practices

- Keep graph state compact and primitive/TypedDict-based for fast msgpack/JSON serialization.
- Inject checkpointers via a factory function for clean unit testing with `InMemorySaver`.
- Enable database retention/archival jobs for old completed threads in Postgres.
- Use connection pooling (`psycopg_pool.AsyncConnectionPool`) for high-throughput `AsyncPostgresSaver` deployments.

## 16. Comparison with Related Concepts

| Backend | Durability | Concurrency | Setup Overhead | Best For |
| :--- | :--- | :--- | :--- | :--- |
| `InMemorySaver` | None (RAM) | Single process | Zero | Tests, scripts, notebooks |
| `SqliteSaver` | Local file | Low (single writer) | Minimal | Local apps, CLI tools, prototypes |
| `PostgresSaver` | Full ACID | High (multi-replica) | Moderate (DB + `.setup()`) | Production services |

## 17. Key Takeaways

- Checkpoints are **immutable superstep snapshots** linked via `parent_config`.
- `pending_writes` protect already-completed sibling nodes when a parallel task fails.
- Swap `InMemorySaver` → `SqliteSaver` → `PostgresSaver` strictly at compilation time.
- Remember to call `.setup()` on Postgres/SQLite-backed savers when initializing fresh databases.

## 18. Interview Questions & Answers

1. **Q: What is the difference between a checkpoint and a `pending_write`?**  
   **A:** A checkpoint captures the committed state after a full superstep succeeds. `pending_writes` capture individual node outputs written mid-superstep so that if a sibling node fails, completed siblings are not re-run on retry.

2. **Q: Why does `get_state_history()` return checkpoints in reverse chronological order?**  
   **A:** Callers most commonly inspect the latest few snapshots first; reverse ordering supports efficient `limit=` pagination from the head of the thread.

3. **Q: What happens if you run `PostgresSaver` without calling `.setup()` first?**  
   **A:** The required checkpoint tables (`checkpoints`, `checkpoint_blobs`, `checkpoint_writes`, `checkpoint_migrations`) won't exist, causing SQL errors on the first read or write.

4. **Q: Should you store raw uploaded PDF bytes inside graph state?**  
   **A:** No. Checkpointers persist state every superstep, which multiplies storage and serialization latency. Store a blob URI and parsed summary instead.

5. **Q: Can you share one `SqliteSaver` across multiple Kubernetes replicas?**  
   **A:** No. SQLite is a local file database and lacks distributed concurrent write safety. Use `PostgresSaver` / `AsyncPostgresSaver`.

## 19. Official Documentation & References

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Time Travel Guide](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

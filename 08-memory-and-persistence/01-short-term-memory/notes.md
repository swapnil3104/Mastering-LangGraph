# Notes — Short-Term Memory

> Module: **08 — Memory & Persistence** | Topic: **01 — Short-Term Memory**

## 1. Introduction

Every call to a compiled LangGraph graph without a checkpointer starts from an empty state and discards all updates when the call finishes. **Short-term memory** solves this problem by automatically persisting the graph's state at every step inside a scoped conversation or workflow session called a **thread**.

## 2. What Is the Concept?

In LangGraph, short-term memory is **thread-scoped persistence** powered by a **checkpointer** (`BaseCheckpointSaver`). When you pass `checkpointer=...` to `builder.compile()` and supply a `thread_id` in `config["configurable"]`, LangGraph reloads the latest saved state before executing new input and saves a new snapshot after each superstep.

For conversational agents, the state schema typically uses `MessagesState` (or a custom `TypedDict` with `Annotated[list[BaseMessage], add_messages]`), so each user message and assistant response is appended cleanly instead of overwriting earlier turns.

## 3. Why It Is Important

- **Multi-turn continuity:** Agents remember earlier user facts, tool outputs, and follow-up clarifications within the same chat session.
- **Fault tolerance:** If a downstream node crashes or times out, execution can resume from the last saved superstep instead of restarting from scratch.
- **Human-in-the-loop readiness:** Pausing for approval requires serializing the exact in-flight state until the user responds.
- **Auditability & debugging:** Every turn is backed by reproducible state snapshots you can inspect with `get_state()` or replay with `get_state_history()`.

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **Thread (`thread_id`)** | A unique string identifying one independent conversation or workflow run. |
| **Checkpointer** | An implementation of `BaseCheckpointSaver` that reads/writes state snapshots. |
| **Checkpoint** | A serialized snapshot of graph channels, versions, metadata, and `pending_writes` at a superstep boundary. |
| **Superstep** | One synchronous execution wave in LangGraph's Pregel runtime where all ready nodes run and commit state updates together. |
| **`MessagesState`** | Built-in `TypedDict` providing `messages: Annotated[list[AnyMessage], add_messages]`. |
| **`add_messages` reducer** | Merges incoming messages by message ID (appending new messages, updating matching IDs, and deleting IDs referenced by `RemoveMessage`). |

## 5. How It Works Internally

1. When `graph.invoke(input_data, config={"configurable": {"thread_id": "t1"}})` is called, the Pregel runner queries the checkpointer for the latest checkpoint matching `thread_id`.
2. If found, LangGraph deserializes its `channel_values` as the starting state; otherwise it initializes defaults.
3. Your input update (for example `{"messages": [HumanMessage(...)]}`) is merged through each channel's reducer (`add_messages` appends the new message and assigns a UUID if `id` is missing).
4. After each superstep completes, LangGraph writes a new checkpoint linked via `parent_config` to the previous checkpoint ID.
5. On the next `invoke()` using the same `thread_id`, step 1 resumes from that latest checkpoint.

## 6. Architecture & Execution Flow

```mermaid
sequenceDiagram
    participant U as User Client
    participant G as Compiled StateGraph
    participant C as Checkpointer (InMemorySaver)

    U->>G: invoke("My name is Alice", thread_id="alice")
    G->>C: Load latest checkpoint for "alice"
    C-->>G: None (new thread)
    G->>G: Run node (append Human + AI messages)
    G->>C: Save checkpoint #1 (parent=None)
    G-->>U: "Nice to meet you, Alice!"

    U->>G: invoke("What is my name?", thread_id="alice")
    G->>C: Load latest checkpoint for "alice"
    C-->>G: Checkpoint #1 (2 messages)
    G->>G: Run node (sees prior messages)
    G->>C: Save checkpoint #2 (parent=#1)
    G-->>U: "Your name is Alice."
```

## 7. Important APIs, Classes, Methods & Parameters

| API / Symbol | Import Path | Purpose & Key Parameters |
| :--- | :--- | :--- |
| `InMemorySaver` | `langgraph.checkpoint.memory` | Dict-backed dev/test checkpointer (non-durable). |
| `SqliteSaver` | `langgraph.checkpoint.sqlite` | Local SQLite checkpointer (`from_conn_string("path.db")`). |
| `PostgresSaver` | `langgraph.checkpoint.postgres` | Production Postgres checkpointer (`from_conn_string(DB_URI)` + `.setup()`). |
| `MessagesState` | `langgraph.graph` | Prebuilt state schema with `messages` + `add_messages`. |
| `add_messages` | `langgraph.graph.message` | Reducer that appends, updates by `id`, or deletes via `RemoveMessage`. |
| `graph.compile(checkpointer=...)` | `StateGraph` | Enables short-term persistence on the compiled graph. |
| `graph.get_state(config)` | `CompiledStateGraph` | Returns the latest `StateSnapshot` for the thread. |
| `config` | `RunnableConfig` | Must include `{"configurable": {"thread_id": "<id>"}}`. |

## 8. Syntax & Code Explanations

```python
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import MessagesState, StateGraph, START, END

builder = StateGraph(MessagesState)
builder.add_node("assistant", assistant_node)
builder.add_edge(START, "assistant")
builder.add_edge("assistant", END)

graph = builder.compile(checkpointer=InMemorySaver())

# Every turn targeting the same thread_id shares short-term state.
config = {"configurable": {"thread_id": "thread-alice"}}
graph.invoke({"messages": [HumanMessage(content="Hi, I am Alice.")]}, config=config)
graph.invoke({"messages": [HumanMessage(content="What is my name?")]}, config=config)
```

Notice that you do **not** manually pass previous messages on turn 2—the checkpointer loads them and `add_messages` appends the new `HumanMessage`.

## 9. Step-by-Step Implementation

1. Define your state schema by subclassing `MessagesState` (or annotating `messages` with `add_messages`).
2. Write node functions that read `state["messages"]` and return partial updates (`{"messages": [AIMessage(...)]}`).
3. Wire edges between `START`, your nodes, and `END`.
4. Instantiate a checkpointer (`InMemorySaver()` for dev, `SqliteSaver` / `PostgresSaver` for durable storage) and pass it to `builder.compile(checkpointer=checkpointer)`.
5. Always pass a consistent `thread_id` in `config={"configurable": {"thread_id": ...}}` when calling `invoke()`, `stream()`, or `get_state()`.
6. Verify isolation by calling the graph with a second `thread_id` and asserting it cannot read the first thread's messages.

## 10. Practical Example

See the complete offline script at [`code/01_short_term_memory.py`](./code/01_short_term_memory.py). It demonstrates:
- Multi-turn name recall on `thread-alice`.
- Complete isolation on `thread-bob`.
- Verifying persisted message counts with `graph.get_state(alice_config)`.

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in this documentation audit environment, so the output below illustrates the expected result when executed with `langgraph>=1.0.0`.

```text
Alice turn 1: Nice to meet you, Alice! I will remember that for this thread.
Alice turn 2: Your name is Alice.
Bob turn 1:   I do not know your name yet in this thread.
Alice persisted message count: 4
Short-term memory assertions passed.
```

## 12. Real-World Applications

- **Customer support chatbots** maintaining full troubleshooting context across a single ticket session.
- **Coding copilots** tracking iterative edits, errors, and test runs inside one workspace session.
- **Multi-step form assistants** collecting required fields across several conversational turns before executing an action.
- **Approval workflows** pausing safely between turns while awaiting user confirmation.

## 13. Advantages & Limitations

**Advantages**
- Built into the runtime—zero manual database read/write glue inside nodes.
- Works identically across sync (`invoke`) and async (`ainvoke`) flows.
- Cleanly separates persistence backend choice from graph business logic.

**Limitations**
- Scoped strictly to one `thread_id`; facts do not carry over when a user opens a new chat.
- Unbounded `messages` lists steadily increase token costs, latency, and serialized checkpoint size.
- `InMemorySaver` loses all data when the process restarts.

## 14. Common Mistakes & Troubleshooting

- **Missing `thread_id`:** Calling a checkpointed graph without `config={"configurable": {"thread_id": ...}}` raises a `ValueError` at runtime.
- **Accidentally overwriting state:** Returning a plain `list[BaseMessage]` field *without* `add_messages` replaces prior messages on every turn.
- **Sharing one hardcoded `thread_id` across users:** Causes cross-user data leaks—always derive `thread_id` per user session.
- **Expecting `InMemorySaver` to survive restarts:** Use `SqliteSaver` or `PostgresSaver` for durable storage.

## 15. Best Practices

- Use `InMemorySaver` (preferred over the legacy alias `MemorySaver`) in tests and local demos; use `PostgresSaver` in multi-worker production services.
- Pair short-term memory with `trim_messages` or summarization once chats exceed a target token budget.
- Keep state payloads small and JSON/msgpack-serializable (avoid storing raw DB connections or large binary blobs in state).
- Use `context_schema` + `Runtime[Context]` for static per-run metadata (`user_id`, API clients) rather than polluting persisted thread state.

## 16. Comparison with Related Concepts

| Aspect | Short-Term Memory (Checkpointer) | Long-Term Memory (Store) |
| :--- | :--- | :--- |
| **Scope** | Single `thread_id` | Cross-thread (namespace tuples) |
| **Primary Data** | Execution state & message history | Profiles, facts, preferences, episodic notes |
| **Update Trigger** | Automatic at every superstep | Explicit `store.put()` / `store.delete()` calls |
| **Backends** | `InMemorySaver`, `SqliteSaver`, `PostgresSaver` | `InMemoryStore`, `PostgresStore` |

## 17. Key Takeaways

- Short-term memory in LangGraph = **Checkpointer + `thread_id` + state reducers**.
- `MessagesState` uses `add_messages` so returning new messages appends cleanly.
- Each `thread_id` is fully isolated; use a `Store` whenever data must cross thread boundaries.
- Always plan a message trimming or summarization strategy before shipping to production.

## 18. Interview Questions & Answers

1. **Q: How does LangGraph know which conversation history to load on `graph.invoke()`?**  
   **A:** It reads `config["configurable"]["thread_id"]` and asks the compiled graph's checkpointer for the latest snapshot matching that `thread_id` (and `checkpoint_ns` if inside a subgraph).

2. **Q: What happens if you omit `add_messages` on your `messages` field in a multi-turn graph?**  
   **A:** LangGraph uses a last-write-wins channel by default, so returning `{"messages": [ai_msg]}` replaces the entire history instead of appending.

3. **Q: Why can't you store a live `requests.Session` or open file handle inside `MessagesState`?**  
   **A:** Checkpointers serialize state channels after every superstep. Non-serializable runtime objects cause serialization failures; pass them through `context_schema` / `Runtime[Context]` instead.

4. **Q: When should you migrate from `InMemorySaver` to `SqliteSaver` or `PostgresSaver`?**  
   **A:** Use `InMemorySaver` for unit tests and ephemeral demos, `SqliteSaver` for single-process local persistence, and `PostgresSaver` for durable, concurrent, multi-replica production apps.

5. **Q: Does short-term memory automatically share user preferences when the user starts a new chat thread?**  
   **A:** No. A new `thread_id` starts with an empty checkpoint. Cross-thread personalization requires a LangGraph `Store` (`InMemoryStore` / `PostgresStore`).

6. **Q: How do you inspect the current saved state of a thread without running a node?**  
   **A:** Call `graph.get_state({"configurable": {"thread_id": "<id>"}})`, which returns a `StateSnapshot` containing `.values`, `.next`, `.metadata`, and `.config`.

## 19. Official Documentation & References

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

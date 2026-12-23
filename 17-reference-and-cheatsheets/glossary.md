# LangGraph Glossary

Alphabetical quick-reference definitions of core LangGraph, LangChain, and agent-engineering terms. For an expanded narrative version, see [docs/GLOSSARY.md](../docs/GLOSSARY.md).

---

| Term | Definition |
| :--- | :--- |
| **`add_messages`** | Built-in LangGraph reducer that coerces messages to LangChain objects, assigns missing IDs, upserts by message ID, and processes `RemoveMessage` deletions. |
| **Agent** | An LLM operating in a loop with tools and a system prompt to achieve a goal; in LangGraph, implemented as a `StateGraph` or via `langchain.agents.create_agent`. |
| **Artifact / Context Isolation** | Keeping raw tool outputs, search dumps, and scratchpads inside private/subgraph state and passing only structured summaries across agent boundaries. |
| **BSP (Bulk Synchronous Parallel)** | Compute model from Google's Pregel paper where execution proceeds in synchronous super-steps: active nodes read the previous snapshot, compute updates, and commit together. |
| **Channel** | Per-key storage slot in a graph's state schema governed by an update rule (`LastValue` overwrite by default, or `BinaryOperatorAggregate` when paired with a reducer). |
| **Checkpoint** | Immutable persisted snapshot of a thread's state, channel versions, pending writes, and next nodes saved after a super-step. |
| **Checkpointer** | Persistence backend (`InMemorySaver`, `SqliteSaver`, `PostgresSaver`) implementing checkpoint reads/writes for short-term memory, HITL resume, fault tolerance, and time travel. |
| **`Command`** | Control-flow return object combining a state `update` with a dynamic `goto` destination, a `resume` value for interrupts, or `graph=Command.PARENT` for subgraph-to-parent jumps. |
| **CompiledStateGraph** | Immutable executable runnable produced by calling `StateGraph.compile()`. Exposes `invoke`, `ainvoke`, `batch`, `stream`, `astream`, `get_state`, and `get_state_history`. |
| **Conditional Edge** | Dynamic transition wired via `add_conditional_edges(source, path_fn, path_map)` where `path_fn` inspects state and selects the next node(s). |
| **`context_schema`** | Current v1.0 `StateGraph` parameter typing immutable, run-scoped dependencies (DB pools, user IDs, feature flags) injected into nodes via `Runtime[Context]`. |
| **Durable Execution** | Ability for a long-running workflow to survive crashes, restarts, or pauses by replaying from the last committed checkpoint instead of restarting from scratch. |
| **Edge** | Directed transition connecting nodes (or `START`/`END`). Can be static, fan-out, fan-in, conditional, or cyclic. |
| **`END`** | Sentinel constant marking termination of a graph execution branch. |
| **Fan-Out / Fan-In** | Running multiple nodes in parallel from a single source (fan-out) and merging their outputs in a downstream join node (fan-in) using reducers. |
| **Handoff** | Explicit transfer of execution control and scoped context from one specialist agent to another, commonly implemented with `Command(update=..., goto=...)`. |
| **HITL (Human-in-the-Loop)** | Workflow pattern using `interrupt()` to pause execution, surface context for human approval/editing/rejection, and resume later via `Command(resume=...)`. |
| **`interrupt()`** | Function from `langgraph.types` that checkpoints and pauses a node mid-run until resumed with external input. Requires a checkpointer and `thread_id`. |
| **LangGraph Server** | Production/local HTTP runtime exposing graphs as APIs with threads, runs, streaming, cron jobs, and Studio integration. |
| **LangSmith** | Observability, tracing, evaluation, and prompt-management platform that captures LangGraph node, LLM, tool, and subgraph spans automatically. |
| **MCP (Model Context Protocol)** | Open standard allowing agents to discover and invoke external tools, resources, and prompts over stdio or HTTP servers (via `langchain-mcp-adapters`). |
| **Node** | Sync or async Python callable (or compiled subgraph) that reads state (and optional `Runtime`) and returns a partial state update dict or `Command`. |
| **Reducer** | Pure function attached via `Annotated[T, fn]` controlling how multiple updates (especially parallel writes) merge into a single state key. |
| **`recursion_limit`** | Runtime safeguard (default `25`) capping the number of super-steps allowed per run before raising `GraphRecursionError`. |
| **`RemoveMessage`** | Special message marker used with `add_messages` to delete specific messages by `id` (or clear all with `REMOVE_ALL_MESSAGES`). |
| **`RetryPolicy`** | Node-level retry configuration (`max_attempts`, `initial_interval`, `backoff_factor`, `retry_on`) for transient network or provider failures. |
| **`Runtime`** | Dependency-injection object (`from langgraph.runtime import Runtime`) passed to nodes to access `runtime.context`, `runtime.store`, and `runtime.stream_writer`. |
| **`Send`** | Dynamic fan-out primitive (`Send("worker", payload)`) returned from a conditional edge to spawn parallel map-reduce worker executions. |
| **Short-Term vs Long-Term Memory** | Short-term memory is thread-scoped checkpoint history; long-term memory is cross-thread data persisted in a `Store` (`InMemoryStore`, `PostgresStore`). |
| **`START`** | Sentinel constant marking the entry point of a graph. |
| **State** | Typed shared snapshot (`TypedDict`, `dataclass`, or Pydantic `BaseModel`) flowing across nodes during graph execution. |
| **`StateGraph`** | Primary builder class in LangGraph's Graph API for declaring schemas, nodes, edges, and compilation options. |
| **Store** | Cross-thread memory interface (`put`, `get`, `search`, `delete`) organized by hierarchical namespaces, supporting optional vector semantic search. |
| **Stream Mode** | Output granularity for `.stream()`/`.astream()`: `"values"`, `"updates"`, `"messages"`, `"custom"`, or `"debug"`. |
| **Subgraph** | A complete `CompiledStateGraph` embedded as a node inside a parent graph for modular, reusable, or context-isolated teams. |
| **Super-step** | One synchronous tick of the Pregel runtime where all currently scheduled nodes execute and commit their updates atomically. |
| **Supervisor** | Central coordinator node/agent that routes tasks to specialized worker agents, evaluates results, and decides when to finish. |
| **Thread ID** | Unique string passed in `config["configurable"]["thread_id"]` isolating checkpointed state for a conversation or job run. |
| **Time Travel** | Inspecting, replaying, or forking execution from an earlier checkpoint using `get_state_history()` and `update_state()`. |
| **`ToolNode`** | Prebuilt node from `langgraph.prebuilt` that executes `tool_calls` emitted by the last `AIMessage` and returns corresponding `ToolMessage` objects. |

# 📖 LangGraph & Agentic AI Glossary

> A fast, alphabetical reference of essential terms used across **`Mastering-LangGraph`**.

---

## A–E

| Term | Definition |
| :--- | :--- |
| **Agent** | An LLM-powered system that dynamically chooses actions/tools in a loop to reach a goal. |
| **Agentic RAG** | RAG enhanced with query rewriting, relevance grading, fallback search, and retry cycles. |
| **BSP (Bulk Synchronous Parallel)** | Execution model where nodes run concurrently on a frozen snapshot and synchronize at barriers. |
| **Channel** | Underlying LangGraph storage primitive backing each state key (`LastValue`, `BinaryOperatorAggregate`, etc.). |
| **Checkpoint** | Immutable snapshot of graph state, next nodes, metadata, and parent link saved after a super-step. |
| **Checkpointer** | Persistence adapter storing/loading checkpoints scoped by `thread_id`. |
| **`Command`** | Primitive allowing a node to update state *and* dynamically route to target node(s) in one return. |
| **Conditional Edge** | Edge that executes a router function over state to pick the next node dynamically. |
| **Corrective RAG (CRAG)** | Pattern that grades retrieved documents and falls back to web search/rewrite when relevance is low. |
| **Durable Execution** | Ability to pause, crash, restart, and resume a workflow cleanly from its last checkpoint. |
| **Edge** | Directed transition connecting two nodes (or `START`/`END`). |

## F–M

| Term | Definition |
| :--- | :--- |
| **Fan-Out / Fan-In** | Running multiple branches in parallel and merging their outputs at a downstream node. |
| **Functional API** | Authoring style (`@entrypoint`, `@task`) bringing durability to standard Python control flow. |
| **HITL (Human-in-the-Loop)** | Workflow pausing with `interrupt()` for human approval, input, or editing before resuming. |
| **`InMemorySaver`** | Built-in RAM checkpointer ideal for local tests and demos (non-persistent across restarts). |
| **`interrupt()`** | Function pausing graph execution inside a node until resumed with `Command(resume=...)`. |
| **LangChain** | Ecosystem layer providing standardized LLM, tool, retriever, and integration components. |
| **LangGraph** | Low-level stateful cyclic graph orchestration framework and runtime. |
| **LangSmith** | Observability, tracing, dataset, evaluation, and monitoring platform. |
| **LCEL** | LangChain Expression Language (`|`) for composing linear `Runnable` pipelines. |
| **Long-Term Memory (`Store`)** | Cross-thread namespaced storage for user profiles, preferences, and learned facts. |
| **MCP (Model Context Protocol)** | Open standard for connecting AI agents cleanly to external tools, data sources, and prompts. |
| **`MessagesState`** | Prebuilt state schema with `messages: Annotated[list[AnyMessage], add_messages]`. |

## N–Z

| Term | Definition |
| :--- | :--- |
| **Node** | Callable Python function (sync or async) that receives state and returns partial updates. |
| **Pending Writes** | Writes saved by completed sibling tasks in a super-step so retries skip already-finished work. |
| **Pregel** | Google's large-scale graph-processing engine inspiring LangGraph's super-step runtime. |
| **ReAct** | Reasoning + Acting loop where a model alternates thinking, calling tools, and observing results. |
| **`recursion_limit`** | Safety cap (default `25`) limiting super-steps to prevent infinite cycles. |
| **Reducer** | Merge function (`operator.add`, `add_messages`, custom) combining updates to a state key. |
| **Runnable** | LangChain's standard composable execution interface (`invoke`, `batch`, `stream`). |
| **`Send`** | Primitive spawning dynamic parallel node invocations (map-reduce fan-out) at runtime. |
| **Short-Term Memory** | Conversation/workflow state scoped to a single `thread_id` via a checkpointer. |
| **State** | Typed shared snapshot representing data flowing through a graph. |
| **`StateGraph`** | Primary builder class for defining stateful LangGraph workflows. |
| **Subgraph** | Compiled graph nested as a node inside a larger parent graph. |
| **Super-Step** | One synchronized round of Plan → Parallel Execute → Reduce & Checkpoint. |
| **Supervisor** | Multi-agent pattern where a central agent delegates tasks to specialized worker agents. |
| **Thread ID (`thread_id`)** | Identifier isolating one session/conversation's checkpoint history. |
| **Time Travel** | Replaying or forking execution from any historical checkpoint. |
| **`ToolNode`** | Prebuilt LangGraph node that executes tool calls requested by an LLM. |
| **Trace / Run** | Nested observability log in LangSmith recording inputs, outputs, tokens, and latency. |

# Notes — LangGraph Interview Questions & Answers

> **Module:** `16 — Practice & Assessments` | **Lesson:** `06 — Interview Questions`  
> **Target Version:** `langgraph >= 1.0.0`, `langchain >= 1.0.0`

Structured interview bank grouped by seniority and architectural depth. Aim to answer each question out loud in 60–90 seconds using **Definition → Internal Mechanism → Trade-off / Example**.

---

## 1. Fundamentals & Mental Model

### Q1. What is LangGraph and how does it differ from classic LangChain chains?
**A:** LangGraph is a low-level orchestration runtime modeling AI applications as **stateful directed graphs** supporting cycles, conditional branching, durable checkpoints, and human-in-the-loop pauses. Classic chains (LCEL) excel at acyclic DAG pipelines, whereas LangGraph handles agent loops, retries, parallel fan-out/fan-in, and long-running state machines natively.

### Q2. Explain the Pregel super-step execution model in LangGraph.
**A:** Inspired by Google's Pregel BSP model, LangGraph runs in discrete synchronous **super-steps**. In each super-step, all scheduled active nodes read the previous committed state snapshot, execute (concurrently when parallel), and emit partial updates. At the end of the super-step, channel reducers merge all updates atomically, a checkpoint is saved (if enabled), and outgoing edges schedule the next super-step.

### Q3. Why shouldn't every workflow be an autonomous agent?
**A:** Autonomy adds latency, cost, and unpredictability. Follow the workflows-vs-agents spectrum: use deterministic chaining/routing when steps are known in advance, and reserve autonomous LLM tool-calling loops only for genuinely ambiguous subtasks.

### Q4. What are the core breaking/evolutionary updates in LangGraph v1.0?
**A:** High-level agent creation moved from deprecated `langgraph.prebuilt.create_react_agent` to `langchain.agents.create_agent` (with middleware hooks). `StateGraph` adopted `context_schema` (replacing `config_schema`) and `input_schema`/`output_schema` (replacing `input`/`output`), and `MessageGraph` was superseded by `StateGraph(MessagesState)`.

---

## 2. State, Schemas & Reducers

### Q5. Compare `TypedDict`, `dataclass`, and Pydantic `BaseModel` for graph state.
**A:** `TypedDict` is the default—zero runtime overhead and clean static typing. `dataclass` adds default factories and attribute access. Pydantic `BaseModel` enforces runtime validation/coercion at boundaries at a slight performance cost. Regardless of schema, nodes always return partial `dict` updates (or `Command`).

### Q6. What causes `InvalidUpdateError` and how do you fix it?
**A:** Unannotated keys use `LastValue` channels accepting at most one write per super-step. When two parallel nodes write the same unannotated key, LangGraph raises `InvalidUpdateError`. Fix it by attaching a pure reducer (`Annotated[list[str], operator.add]` or custom dedup merge) or splitting keys per branch.

### Q7. How does `add_messages` differ from `operator.add` for conversation history?
**A:** `operator.add` blindly concatenates lists. `add_messages` coerces message-like tuples/dicts to LangChain `BaseMessage` objects, assigns missing UUIDs, **upserts** messages sharing an existing `id`, and processes `RemoveMessage` deletions (including `REMOVE_ALL_MESSAGES`).

### Q8. Why separate `input_schema`, `output_schema`, and internal `OverallState`?
**A:** It protects public API contracts. Internal scratchpads, retrieved document chunks, retry counters, and confidence scores remain accessible to graph nodes without leaking to external callers.

---

## 3. Control Flow, Subgraphs & Dynamic Execution

### Q9. When should you use `Command` vs `add_conditional_edges`?
**A:** Use `add_conditional_edges` when routing is a pure read-only decision separate from node execution. Use `Command(update={...}, goto=...)` when a node needs to mutate state *and* pick the next destination atomically (e.g., supervisor routing or agent handoffs).

### Q10. How does `Send` enable map-reduce workflows?
**A:** A conditional edge function returns `[Send("worker", {"item": x}) for x in state["items"]]`. LangGraph dynamically spawns one parallel `"worker"` invocation per payload (unknown count at compile time) and merges results back through reducer-backed parent channels.

### Q11. How do subgraphs prevent context rot in multi-agent systems?
**A:** Each specialist subgraph maintains private state and message history for raw tool outputs and intermediate reasoning. Only a compact structured artifact is mapped back into the parent graph's state.

---

## 4. Persistence, Memory & Human-in-the-Loop

### Q12. Compare a Checkpointer and a Store.
**A:** A **Checkpointer** (`InMemorySaver`, `SqliteSaver`, `PostgresSaver`) saves thread-scoped super-step snapshots for multi-turn continuity, HITL resume, fault tolerance, and time travel. A **Store** (`InMemoryStore`, `PostgresStore`) persists cross-thread long-term memory organized by namespaces with optional semantic vector search.

### Q13. Walk through what happens internally during `interrupt()` and `Command(resume=...)`.
**A:** Calling `interrupt(payload)` raises a special pause signal, saves the checkpoint, and returns the payload to the caller. On `app.invoke(Command(resume=value), config=same_thread_cfg)`, LangGraph reloads the checkpoint and **re-executes the node from line 1**; when execution reaches the matching `interrupt()` call, it returns `value` instead of pausing again.

### Q14. What are the two golden rules of safe `interrupt()` usage?
**A:** (1) Never execute non-idempotent side effects *before* `interrupt()` inside the same node (they will fire twice on resume). (2) Keep the order of multiple `interrupt()` calls within a node deterministic, because resume values match by call index.

### Q15. How does time travel work in LangGraph?
**A:** Checkpoints are immutable. `get_state_history(config)` lists prior `StateSnapshot` objects newest-first; `update_state(old_snap.config, values)` forks a *new* checkpoint descending from that snapshot without erasing history, allowing safe replay and A/B debugging.

---

## 5. Multi-Agent, RAG & Production Architecture

### Q16. Compare Supervisor, Hierarchical, and Decentralized Swarm topologies.
**A:** **Supervisor** uses one central coordinator routing to specialists (predictable, easy to audit). **Hierarchical** nests sub-supervisors for large teams (>6–8 agents). **Swarm** lets peer agents hand off directly via `Command` (lower latency on clear handoffs, harder to bound without iteration caps).

### Q17. Why add Corrective RAG (CRAG) or Self-RAG on top of naive RAG?
**A:** Naive retrieve→generate fails silently when retrieved chunks are irrelevant or stale. CRAG grades chunk relevance and triggers query rewrite or web fallback; Self-RAG adds hallucination and answer-usefulness grading loops bounded by retry caps.

### Q18. How do you make long-running graphs fault tolerant?
**A:** Combine durable checkpointers (`PostgresSaver`), node-level `RetryPolicy` with exponential backoff for transient errors, explicit idempotency keys for external writes, bounded `recursion_limit`, and structured error channels for graceful partial-failure degradation.

### Q19. How would you design a CI/CD test strategy for a LangGraph agent?
**A:** Layer three checks: (1) fast offline unit tests per node and router with fake LLMs/tools, (2) integration tests verifying checkpointing, thread isolation, interrupts, and resume, and (3) LangSmith evaluation datasets scoring tool trajectories, groundedness, and latency against regressions.

### Q20. What metrics do you monitor for a LangGraph app in production?
**A:** Per-node latency (p50/p95/p99), token usage and cost per thread, retry/error rates, `GraphRecursionError` frequency, interrupt wait times, tool call failure rates, and evaluation quality scores via LangSmith traces.

---

## Official Documentation & References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Building Effective Agents (Anthropic)](https://www.anthropic.com/research/building-effective-agents)

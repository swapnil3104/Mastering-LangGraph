# References — Real-World Examples

## Official LangGraph Documentation

- [Interrupts Guide](https://docs.langchain.com/oss/python/langgraph/interrupts) — Canonical patterns for clarification, review/edit, approval, and tool-gating workflows.
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Idempotency, crash safety, and deterministic replay for production workflows.
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — Deploying persistent checkpointers (`PostgresSaver`, `SqliteSaver`) across multi-worker systems.
- [Time Travel Guide](https://docs.langchain.com/oss/python/langgraph/use-time-travel) — Debugging, auditing, and forking historical runs.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Full architectural overview of LangGraph.

## API Reference & Community Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete Python API reference for `langgraph>=1.0.0`.
- [LangChain Academy](https://academy.langchain.com/) — Production LangGraph & HITL courses.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Release notes, checkpointer packages, and reference architectures.

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Legacy / Discouraged |
| :--- | :--- | :--- |
| HITL pausing | `interrupt(envelope_dict)` | Blocking `input()` or ad-hoc polling flags |
| Decision routing | `Command(goto=..., update=...)` + `Command(resume=...)` | Mutating internal state directly from UI endpoints |
| Development checkpointer | `InMemorySaver` (never for production) | `MemorySaver` alias |
| Production checkpointer | `PostgresSaver` / durable DB checkpointer | In-memory state in multi-worker deployments |

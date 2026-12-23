# References — Integration Testing

## Official Documentation

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test) — Official patterns for compiled graph tests, fixture isolation, and state assertions.
- [LangGraph Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel) — Inspecting checkpoints and replaying thread histories created by `InMemorySaver`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Super-steps, persistence, interrupts, and `Command` execution model.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — API docs for `InMemorySaver`, `interrupt`, `Command`, `get_state`, and `CompiledStateGraph`.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Real integration test examples inside the upstream repository.
- [LangChain Academy](https://academy.langchain.com/) — Hands-on lessons on persistence, human-in-the-loop interrupts, and graph verification.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Current (`langgraph>=1.0.0` / `langchain>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` | `InMemorySaver` is the canonical v1+ class for isolated integration test checkpointers. |
| `interrupt(payload)` + `Command(resume=value)` | Ad-hoc state flags / polling loops | Native interrupt/resume cleanly tests pause and restart transitions. |
| `builder.add_edge(START, ...)` / `END` | `set_entry_point` / `set_finish_point` | Explicit `START`/`END` edges keep topology tests readable. |
| `LANGSMITH_TRACING` / `LANGSMITH_API_KEY` | `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY` | Always prefer `LANGSMITH_*` environment variables in CI/CD configs. |
| `LANGSMITH_PROJECT` / `LANGSMITH_ENDPOINT` | `LANGCHAIN_PROJECT` / `LANGCHAIN_ENDPOINT` | Updated LangSmith namespace for trace routing and endpoints. |

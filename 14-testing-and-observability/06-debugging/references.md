# References — Debugging

## Official Documentation

- [LangGraph Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel) — Official walkthrough for `get_state_history`, checkpoint replay, and `update_state` forking.
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Correlating local debug sessions with full production trace trees.
- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test) — Turning reproduced bugs into permanent regression tests.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Streaming modes (`values`, `updates`, `debug`) and super-step execution semantics.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Signatures for `get_state`, `get_state_history`, `update_state`, and `stream`.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Issue tracker and reference debugging patterns.
- [LangChain Academy](https://academy.langchain.com/) — Deep-dive lessons on time-travel debugging and Studio inspection.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Current (`langgraph>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `InMemorySaver` | `MemorySaver` | Required checkpointer for local `get_state_history` and replay debugging. |
| `graph.stream(..., stream_mode="debug")` | Ad-hoc `print()` debugging inside nodes | Emits structured `task` and `task_result` payloads per super-step. |
| `graph.update_state(snapshot.config, patch)` + `graph.invoke(None, config=fork_cfg)` | Mutating state dicts in place | Non-destructive branching preserves the original checkpoint lineage. |
| `LANGSMITH_TRACING` / `LANGSMITH_API_KEY` | `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY` | Use `LANGSMITH_*` variables for remote trace debugging. |

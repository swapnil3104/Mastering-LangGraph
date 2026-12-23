# References — Unit Testing

## Official Documentation

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test) — Official guidance for unit and integration testing LangGraph nodes, graphs, and checkpointers.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Core concepts for `StateGraph`, `START`, `END`, reducers, and `Command`.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Signatures for `StateGraph`, `Command`, and state annotations.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, test suites, and release notes.
- [LangChain Academy](https://academy.langchain.com/) — Structured courses covering LangGraph development and testing patterns.

## Testing Ecosystem References

- `pytest` — Standard Python test runner, fixtures, parametrization, and exception assertions.
- `pytest-asyncio` — Async test support for `async def` node functions and `ainvoke`.
- `typing_extensions.TypedDict` & `typing.Annotated` — Strongly typed state schemas and reducer bindings.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Current (`langgraph>=1.0.0` / `langchain>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `builder.add_edge(START, "node")` / `END` | `builder.set_entry_point("node")` / `set_finish_point(...)` | Prefer explicit `START` and `END` edges for clarity and consistency. |
| `InMemorySaver` (`langgraph.checkpoint.memory`) | `MemorySaver` alias | Use `InMemorySaver` as the canonical in-memory checkpointer class name. |
| `Command(update=..., goto=...)` | Separate node + manual flag routing when atomic update/route is needed | `Command` simplifies unit testing of dynamic routing nodes. |
| `LANGSMITH_TRACING=true` | `LANGCHAIN_TRACING_V2=true` | Use `LANGSMITH_*` env vars if enabling tracing during test runs. |
| `LANGSMITH_API_KEY` | `LANGCHAIN_API_KEY` | Legacy `LANGCHAIN_*` env vars are superseded by `LANGSMITH_*`. |
| `LANGSMITH_PROJECT` | `LANGCHAIN_PROJECT` | Modern project scoping environment variable for LangSmith. |

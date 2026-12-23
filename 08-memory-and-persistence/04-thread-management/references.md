# References — Thread Management

## Official Documentation

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — Threads, `thread_id`, `checkpoint_ns`, and checkpointer operations.
- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory) — Scoping short-term vs. long-term memory across users and threads.
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/) — `delete_thread`, `get_state`, and `get_state_history`.

## Further Learning

- [LangChain Academy](https://academy.langchain.com/) — Multi-user agent architecture patterns.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Checkpointer thread cleanup implementations.

## Current (`>=1.0.0`) vs. Deprecated / Legacy APIs

| Current (`langgraph>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `checkpointer.delete_thread(thread_id)` | Mutating internal dict/SQL tables manually | Safe, backend-agnostic thread purge API. |
| `context_schema` (`user_id`) + `config["configurable"]["thread_id"]` | Mixing auth fields into untyped state dicts | Separates identity from session timeline. |
| `graph.get_state(config, subgraphs=True)` | Guessing internal subgraph keys | Cleanly inspects nested `checkpoint_ns` state. |

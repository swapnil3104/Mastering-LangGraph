# References — Beginner Exercises

## Official LangGraph Documentation

- [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level mental model of stateful graph execution.
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart) — Minimal end-to-end graph construction tutorial.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Defining `State`, nodes, reducers, static edges, and conditional routing.
- [Thinking in LangGraph](https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph) — How to decompose problems into nodes and state contracts.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Exact signatures for `StateGraph`, `START`, `END`, and `CompiledStateGraph`.

## Learning Platforms & Source

- [LangChain Academy](https://academy.langchain.com/) — Free official video walkthroughs for LangGraph fundamentals.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, examples, and release notes.

## Current (`>= 1.0.0`) vs Deprecated APIs

- **Current:** `builder.add_edge(START, "first")` and `builder.add_edge("last", END)` (preferred over legacy `set_entry_point` / `set_finish_point`).
- **Current:** `StateGraph(State)` with explicit `TypedDict` schema (replaces deprecated `MessageGraph`).
- **Current:** `from langchain.agents import create_agent` when moving to LLM agents (replaces deprecated `langgraph.prebuilt.create_react_agent`).

# References — Command API

## Official LangGraph Documentation

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Official guide to `Command(update=..., goto=...)`, parallel `goto`, and `Command[Literal[...]]` type hints.
- [Using Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) — Jumping from a child subgraph back into a parent graph using `graph=Command.PARENT`.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — Control-flow semantics combining state updates and dynamic routing.

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `langgraph.types.Command`, `Command.PARENT`, and `Send`.
- [LangChain Academy](https://academy.langchain.com/) — Multi-agent handoff examples built with `Command`.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of `Command` and `Send`.

## Current (`>=1.0.0`) vs Legacy/Deprecated APIs

| Use (LangGraph `>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `from langgraph.types import Command` | Writing throwaway `next_node` fields just for handoffs | Clean atomic update + navigation API. |
| `Command[Literal["a", "b"]]` return annotation | Unannotated `-> Command` | Required for accurate Mermaid graph rendering. |
| `Command(..., graph=Command.PARENT)` | Custom exception hacks to bubble out of subgraphs | First-class parent navigation supported by runtime. |

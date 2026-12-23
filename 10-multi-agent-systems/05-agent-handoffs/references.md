# References — Agent Handoffs

## Official Documentation

- [LangChain Multi-Agent Overview (Handoffs Pattern)](https://docs.langchain.com/oss/python/langchain/multi-agent) — Official guidance on handoffs, `Command`, and state updates.
- [LangGraph Graph API (`Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Atomic `update` + `goto` + `graph=Command.PARENT` semantics.
- [LangGraph Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) — Subgraph boundaries when bubbling handoffs upward.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Runtime execution model and superstep atomicity.

## API References & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>= 1.0.0`) vs. Deprecated APIs

| Use This (Current `>= 1.0.0`) | Instead Of (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | Current agent factory for tool-triggered handoffs. |
| `InjectedToolCallId` + `ToolMessage` inside `Command(update=...)` | Handing off without closing the `tool_call_id` | Prevents LLM provider 400 protocol errors. |
| Immutable `return_stack` slicing (`stack[:-1]`) | Mutating `state["return_stack"].pop()` in place | Preserves checkpoint integrity and replayability. |

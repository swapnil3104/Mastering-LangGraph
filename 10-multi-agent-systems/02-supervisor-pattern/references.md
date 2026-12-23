# References — Supervisor Pattern

## Official Documentation

- [LangChain Multi-Agent Overview (Subagents Pattern)](https://docs.langchain.com/oss/python/langchain/multi-agent) — How central supervisor agents coordinate specialist subagents as tools.
- [LangGraph Graph API (`Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Atomic state updates and dynamic routing with `Command(update=..., goto=...)`.
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Orchestrator-workers and structured routing patterns.
- [LangGraph Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) — Encapsulating worker internals cleanly inside compiled subgraphs.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Superstep execution and durable checkpointing.

## API References & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>= 1.0.0`) vs. Deprecated APIs

| Use This (Current `>= 1.0.0`) | Instead Of (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | Unified v1 agent builder supporting tools, structured output, and middleware. |
| `Command(update=..., goto=...)` with `Literal[...]` return hint | Separate state flag + duplicated `add_conditional_edges` boilerplate | Single atomic return; clearer graph introspection. |
| Custom `StateGraph` supervisor / subagent-as-tool | Legacy prebuilt wrappers hiding routing & state contracts | Explicit schemas give better control over context isolation and retries. |

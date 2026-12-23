# References — Customer Support Agent

## Official LangGraph & LangChain Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Stateful execution model and graph lifecycle.
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts) — `interrupt()`, `Command(resume=...)`, and node re-execution rules.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Thread checkpointers (`InMemorySaver`, Postgres) required for durable pauses.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `Command`, `context_schema`, and `Runtime` dependency injection.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Routing and guardrail workflow design.

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>=1.0.0`) vs. Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Deprecated / Replaced |
| :--- | :--- | :--- |
| Prebuilt ReAct agent | `langchain.agents.create_agent` | `langgraph.prebuilt.create_react_agent` (deprecated in v1) |
| Runtime policy injection | `StateGraph(State, context_schema=SupportContext)` + `Runtime` | `config_schema=` parameter (deprecated in favor of `context_schema=`) |
| Human-in-the-loop pause | `interrupt(payload)` + `Command(resume=value)` | Legacy static breakpoint-only workflows for dynamic approvals |
| In-memory checkpointer | `InMemorySaver` | Older references to `MemorySaver` alias |

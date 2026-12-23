# References — Dynamic Routing

## Official Documentation

- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Official guide covering `Command`, `Send`, map-reduce fan-out, conditional edges, and `Command.PARENT` subgraph routing.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level overview of LangGraph control flow primitives.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — How checkpoints capture `Command` updates and dynamic `Send` tasks.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Authoritative signatures for `Command`, `Send`, `StateGraph.add_node(..., destinations=...)`, and `add_conditional_edges`.
- [LangChain Academy](https://academy.langchain.com/) — Guided tutorials on map-reduce and multi-agent routing.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of `langgraph/types.py` and Pregel task planning.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| Routing + state update | `from langgraph.types import Command` | Separate node writing a temporary `next_step` key + conditional edge |
| Dynamic map-reduce fan-out | `from langgraph.types import Send` | Manual loops inside a single node (loses parallelism and per-task checkpointing) |
| Subgraph -> parent jump | `Command(goto="...", update=..., graph=Command.PARENT)` | Passing boolean escalation flags back to parent conditional edges |
| Runtime dependency injection | `StateGraph(State, context_schema=Ctx)` + `Runtime[Ctx]` | `config_schema=Ctx` (deprecated) |

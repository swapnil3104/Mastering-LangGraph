# References — Multiple State Schemas

## Official Documentation

- [Input/Output & Private Schemas](https://docs.langchain.com/oss/python/langgraph/graph-api#define-input-and-output-schemas) — Defining `input_schema`, `output_schema`, and private intermediate schemas.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Practical patterns for encapsulating graph and subgraph interfaces.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Architecture overview of stateful graphs and boundaries.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `StateGraph` constructor parameters and `add_node` overrides.

## Learning Resources

- [LangChain Academy](https://academy.langchain.com/) — Schema design for production multi-agent systems and subgraphs.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Examples of private state schemas and boundary filtering.

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current API (`langgraph>=1.0.0`) | Deprecated / Avoid | Notes |
| :--- | :--- | :--- | :--- |
| Input boundary | `StateGraph(State, input_schema=InputState)` | `input=InputState` | Explicit keyword name introduced for clarity. |
| Output boundary | `StateGraph(State, output_schema=OutputState)` | `output=OutputState` | Filters public `.invoke()` return dict. |
| Runtime context | `StateGraph(State, context_schema=Ctx)` | `config_schema=Ctx` | Keep read-only dependencies out of state entirely. |
| Message graphs | `StateGraph(MessagesState)` | `MessageGraph` | Unified API for messaging + custom schemas. |

# References — Multi-Agent Fundamentals

## Official Documentation

- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent) — Conceptual taxonomy of subagents, handoffs, routers, and multi-agent trade-offs.
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — The workflows-to-agents spectrum: chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer, and agents.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Core Pregel-inspired BSP execution model, state persistence, and durable runtime guarantees.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `StateGraph`, reducers, conditional edges, `Command`, and `Send` primitives.
- [LangGraph Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) — Composing agents as modular compiled subgraphs with shared or transformed state.

## API References & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/) — Guided courses on LangGraph fundamentals and multi-agent systems.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, examples, and release notes.

## Current (`>= 1.0.0`) vs. Deprecated APIs

| Use This (Current `>= 1.0.0`) | Instead Of (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | `create_agent` is the unified v1 agent factory built on LangGraph runtime with middleware hooks. |
| `StateGraph` + `Command(update=..., goto=...)` | Legacy string-only router hacks coupled to hidden globals | `Command` updates state and selects the next node atomically. |
| `from langgraph.checkpoint.memory import InMemorySaver` | Unmaintained custom dict checkpointers | `InMemorySaver` (also aliased as `MemorySaver`) is the standard in-memory checkpointer for dev/testing. |
| `context_schema=...` + `Runtime[MyContext]` | Stuffing static config/clients into graph state or `config["configurable"]` | Keeps immutable runtime dependencies out of persisted checkpoints. |

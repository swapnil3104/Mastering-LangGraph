# References — Workflow Design Patterns

## Official LangGraph Documentation

- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Canonical LangGraph reference covering Prompt Chaining, Routing, Parallelization, Orchestrator-Worker, Evaluator-Optimizer, and Agents.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Primitives implementing every pattern (`StateGraph`, `add_conditional_edges`, reducers, `Send`, `Command`, `defer=True`).
- [Using Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) — Composing multiple patterns cleanly as modular subgraphs.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — Superstep execution and runtime guarantees.

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete Python API reference for LangGraph v1.0+.
- [LangChain Academy](https://academy.langchain.com/) — Guided courses on workflows and agentic architectures.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, examples, and release notes.

## Current (`>=1.0.0`) vs Legacy/Deprecated APIs

| Pattern | Current LangGraph `>=1.0.0` Implementation | Avoid |
| :--- | :--- | :--- |
| Prompt Chaining | `StateGraph` + `add_sequence`/`add_edge` + gate | Monolithic single-node function hiding intermediate checkpoints |
| Routing | Classifier node + `add_conditional_edges` + `path_map` + fallback | Order-dependent `if/elif` chains without fallback |
| Parallelization | Static fan-out + pure reducers + `add_edge([...], "join")` | Shared `LastValue` writes causing `InvalidUpdateError` |
| Orchestrator-Worker | Planner + `from langgraph.types import Send` + narrow `WorkerState` | Hardcoding fixed worker copies or sequential Python loops |
| Evaluator-Optimizer | Bounded cycle + `max_attempts` exit + `recursion_limit` | Unbounded loops relying solely on `GraphRecursionError` |

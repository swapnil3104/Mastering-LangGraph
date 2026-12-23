# References — Parallel Agents

## Official Documentation

- [LangGraph Graph API (`Send` & Map-Reduce)](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Dynamic fan-out, isolated worker arguments, and reducer semantics.
- [LangGraph Workflows & Agents (Parallelization)](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Sectioning and voting parallelization patterns.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Pregel BSP superstep execution model.
- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent) — Coordinating parallel specialists safely.

## API References & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>= 1.0.0`) vs. Deprecated APIs

| Use This (Current `>= 1.0.0`) | Instead Of (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| `from langgraph.types import Send` | Manual `ThreadPoolExecutor` inside a single node | Keeps checkpointing, retries, streaming, and `max_concurrency` native. |
| Pure keyed/sorted reducer (`merge_by_task_id`) | Unordered `operator.add` when order matters | Eliminates flaky ordering from parallel jitter. |
| `config={"max_concurrency": N}` | Unbounded fan-out bursts | Protects upstream API rate limits. |

# References — Security & Guardrails

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Modeling explicit control flow, conditional gates, and human-in-the-loop checkpoints.
- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test) — Writing regression tests for adversarial prompts, policy blocks, and redaction rules.
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Auditing blocked requests, policy violations, and PII-safe trace filtering.
- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Dataset-based red-team evaluations and online monitoring of safety metrics.
- [LangGraph Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel) — Auditing historical state snapshots during security incident reviews.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `interrupt`, `Command`, `StateGraph`, and `recursion_limit` docs.
- [LangChain Academy](https://academy.langchain.com/) — Human-in-the-loop safety gates and production governance patterns.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Security policies and upstream updates.

## Current (`>=1.0.0`) vs. Deprecated APIs & Environment Variables

| Current (`langgraph>=1.0.0` / `langsmith`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `interrupt(payload)` + `Command(resume=...)` | Unstructured approval booleans | Native HITL pauses guard sensitive tool calls reliably across restarts. |
| `ToolNode` with explicit allowlist validation | Unrestricted dynamic tool dispatch | Restrict callable tools via allowlists and validated schemas. |
| `recursion_limit` in `RunnableConfig` | Unbounded agent loops | Mitigates denial-of-wallet and runaway execution risks. |
| `LANGSMITH_TRACING` / `LANGSMITH_API_KEY` | `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY` | Combine with `hide_inputs`/`hide_outputs` or redaction hooks to prevent PII leaks. |

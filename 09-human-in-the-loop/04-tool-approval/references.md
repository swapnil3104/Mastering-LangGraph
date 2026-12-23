# References — Tool Approval

## Official LangGraph Documentation

- [Interrupts Guide](https://docs.langchain.com/oss/python/langgraph/interrupts) — Review/edit/reject patterns for tool calls with `interrupt()` and `Command(resume=...)`.
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Idempotent external tool calls and safe node replay.
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — Storing proposed and executed tool-call records across threads.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Agent tool loops and `StateGraph` routing.

## API Reference & Additional Learning

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `interrupt`, `Command`, and `Interrupt`.
- [LangChain Academy](https://academy.langchain.com/) — Building safe tool-using agents with HITL.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Example agent-tool approval implementations.

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Legacy / Discouraged |
| :--- | :--- | :--- |
| Tool-call interception | Dynamic `interrupt()` inside a policy-gated review node | Static `interrupt_before=["tools"]` for all tools indiscriminately |
| Editing tool arguments | `Command(resume={"action": "edit", "args": ...})` | Out-of-band mutation of `messages[-1].tool_calls` internals |
| Checkpointer | `InMemorySaver` (dev) / `PostgresSaver` (prod) | `MemorySaver` alias |

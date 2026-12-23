# References — Thread and Run Management

> Module: **13 — LangGraph Deployment** | Lesson: **04**

## Official Documentation

- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpoints, thread history, state updates, and time travel.
- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server) — Running background, streaming, and cron jobs locally.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Interrupts, `Command(resume=...)`, and Pregel supersteps.
- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Inspecting thread histories, interrupts, and cron runs in Studio.
- [LangChain Academy](https://academy.langchain.com/) — Deep-dive lessons on human-in-the-loop and double-texting.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Checkpointer, `Command`, and `interrupt()` APIs.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Runtime implementation and SDK models.

## Current (`>=1.0.0`) vs. Deprecated Terminology & APIs

| Current (`>=1.0.0` / `langgraph-sdk`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `command={"resume": value}` | Passing ad-hoc resume flags inside `input` | First-class protocol support for `interrupt()` resumption. |
| `multitask_strategy` (`reject`/`enqueue`/`interrupt`/`rollback`) | Client-only mutex hacks | Enforced atomically server-side per thread. |
| `on_completion="delete"` for stateless jobs | Cron cleanup scripts deleting stray threads | Prevents unbounded thread table growth. |
| `checkpointer.ttl` in `langgraph.json` | Manual SQL `DELETE` jobs on checkpoint tables | Managed retention pruning built into runtime. |

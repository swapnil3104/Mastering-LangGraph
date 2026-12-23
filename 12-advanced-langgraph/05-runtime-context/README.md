# 05 — Runtime Context

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

Graph **state** holds evolving, checkpointed workflow data (`messages`, `draft`, `status`). **Runtime context** holds immutable, per-invocation dependencies and metadata that should *not* be stored in checkpoints—user IDs, tenant flags, model names, database handles, feature flags, and long-term `BaseStore` references. LangGraph `>=1.0.0` introduces first-class typed dependency injection via **`context_schema`** and **`Runtime[Context]`**.

## Learning Objectives

- Separate **checkpointed graph state** from **non-checkpointed runtime context**.
- Declare a typed context schema (`dataclass` or Pydantic model) with `StateGraph(State, context_schema=...)`.
- Inject `runtime: Runtime[MyContext]` into nodes to access `runtime.context`, `runtime.store`, and `runtime.stream_writer`.
- Migrate cleanly away from legacy `config_schema` and `config["configurable"]` dictionaries.

## Prerequisites

- Understanding of `StateGraph` state schemas and `compile()` options.
- Familiarity with Python `@dataclass` and generic type hints (`Runtime[Ctx]`).

## Concepts Covered

- `context_schema` on `StateGraph`
- `Runtime[Context]` (`from langgraph.runtime import Runtime`)
- Passing `context=...` to `invoke()` / `stream()` / `ainvoke()` / `astream()`
- Accessing `runtime.store` (`InMemoryStore`) and `runtime.stream_writer`
- Multi-tenant isolation, feature flags, and secret/client injection

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Deep-dive notes on `context_schema`, `Runtime[Ctx]`, `store` access, Mermaid diagrams, and interview Q&As |
| [code/01_runtime_context.py](./code/01_runtime_context.py) | Runnable offline demo injecting tenant context, reading/writing `InMemoryStore`, and emitting custom stream events |
| [references.md](./references.md) | Curated official docs and LangGraph `>=1.0.0` vs. deprecated `config_schema` migration notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to master what belongs in `state` vs. `context` vs. `store` vs. `config`.
2. Run the offline example:
   ```bash
   python code/01_runtime_context.py
   ```
3. Notice how switching `context=TenantContext(...)` alters behavior across runs on the *exact same* compiled graph without polluting checkpoints.
4. Review [references.md](./references.md) for current vs. deprecated APIs.

## Expected Outcomes

After completing this topic, you can build multi-tenant, testable, dependency-injected LangGraph applications that keep secrets, clients, and per-request policies completely out of serialized checkpoints.

## Official Documentation

- [Use Graph API — Runtime Context](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence — Store & Checkpointer](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Streaming](https://docs.langchain.com/oss/python/langgraph/streaming)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

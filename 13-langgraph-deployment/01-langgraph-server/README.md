# 01 — LangGraph Server

> Part of [13 — LangGraph Deployment](../README.md).

## Overview

**LangGraph Server** (the runtime powering **LangSmith Deployment**, formerly LangGraph Platform) turns compiled LangGraph graphs into stateful, horizontally scalable HTTP services with built-in persistence, background workers, task queues, streaming, and visual debugging via **LangSmith Studio**. This lesson covers `langgraph.json`, the `langgraph-cli` workflow (`langgraph dev`, `langgraph build`, `langgraph up`), and how the server loads and isolates graph executions.

## Learning Objectives

- Understand the architecture and responsibilities of the LangGraph Server runtime vs. a plain FastAPI wrapper.
- Author and validate a complete `langgraph.json` manifest (`python_version`, `dependencies`, `graphs`, `env`, `store`, `checkpointer`, `auth`, `http`, `image_distro`).
- Choose the right local CLI command (`langgraph dev` vs. `langgraph up` vs. `langgraph build`) for each stage of development.
- Perform preflight checks on graph entrypoints (`./path/to/file.py:variable`) before starting or containerizing a server.

## Prerequisites

- Compiled `StateGraph` knowledge (nodes, edges, reducers, `.compile()`).
- Basic familiarity with Python virtual environments, JSON configuration, and HTTP servers.
- Previous module: [12-advanced-langgraph](../../12-advanced-langgraph/README.md).

## Concepts Covered

- LangGraph Server / LangSmith Agent Server architecture
- `langgraph.json` configuration schema and validation rules
- `langgraph dev` (in-memory hot reload + Studio) vs. `langgraph up` (Docker + Postgres + Redis) vs. `langgraph build`
- Module entrypoint resolution (`module_path:graph_symbol`) and startup lifecycle hooks
- Runtime-injected `checkpointer` and `store` vs. notebook-local `MemorySaver`
- Auth handler hooks (`auth.path`) and custom HTTP app hooks (`http.app`)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering architecture, schema, CLI, examples, and interview Q&As |
| [code/01_langgraph_server.py](./code/01_langgraph_server.py) | Runnable offline `langgraph.json` validator, entrypoint parser, CLI command builder, and preflight simulator |
| [references.md](./references.md) | Curated official docs and Current (`>=1.0.0`) vs. Deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to grasp the server runtime and `langgraph.json` schema.
2. Run the offline preflight validator script:
   ```bash
   python code/01_langgraph_server.py
   ```
3. Study the illustrative `langgraph dev` and `langgraph up` workflows in sections 8–11 of `notes.md`.
4. Review [references.md](./references.md) and proceed to [02-langgraph-api](../02-langgraph-api/README.md).

## Exercises Overview & Expected Outcomes

- **Beginner:** Author a valid multi-graph `langgraph.json` manifest and verify it with the validator.
- **Intermediate:** Extend the validator to detect custom `http.app` and `auth.path` declarations and check `.env` key coverage.
- **Advanced:** Build a preflight CLI report comparing `langgraph dev` vs. `langgraph up` readiness (including `image_distro` and `dockerfile_lines` linting).

## Official Documentation

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

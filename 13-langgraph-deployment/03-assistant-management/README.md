# 03 — Assistant Management

> Part of [13 — LangGraph Deployment](../README.md).

## Overview

In LangGraph Server, a **graph** is the compiled code topology declared in `langgraph.json`, while an **Assistant** is a persisted, **versioned configuration instance** of that graph (combining `config`, `context`, `metadata`, `name`, and `description`). Separating code from assistant configuration lets teams serve multiple personas, prompt templates, model tiers, and tenant customizations from a single deployed graph—with safe rollbacks via immutable version history.

## Learning Objectives

- Distinguish clearly between a **graph** (`graph_id`), an **assistant** (`assistant_id`), and an **assistant version** (`version`).
- Create, search, update, version, rollback, and delete assistants via `langgraph-sdk`.
- Inspect dynamic graph schemas (`input_schema`, `output_schema`, `config_schema`, `state_schema`) and `subgraphs` for client validation.
- Design multi-tenant assistant catalogs and safe canary/rollback workflows using immutable versions.

## Prerequisites

- Completion of [01-langgraph-server](../01-langgraph-server/README.md) and [02-langgraph-api](../02-langgraph-api/README.md).
- Understanding of `RunnableConfig` / `configurable` and typed `context_schema` in `langgraph>=1.0.0`.

## Concepts Covered

- Default auto-created assistant per `graph_id` vs. custom named assistants
- Immutable version snapshots on every `assistants.update()` call
- `set_latest()` atomic rollbacks for prompt/model regressions
- `context` vs. `config["configurable"]` runtime configuration
- Schema discovery (`GET /assistants/{id}/schemas`) and topology visualization (`GET /assistants/{id}/graph`)
- Multi-tenant assistant search, metadata taxonomy, and `if_exists` idempotency (`"do_nothing"` vs. `"raise"`)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering assistant lifecycle, immutable versioning, schemas, and interview Q&As |
| [code/01_assistant_management.py](./code/01_assistant_management.py) | Runnable offline versioned assistant registry supporting `create`, `update`, `get_versions`, `set_latest`, `search`, and `schemas` |
| [references.md](./references.md) | Curated official docs, API references, and Current (`>=1.0.0`) vs. Deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to understand the Graph → Assistant → Version hierarchy.
2. Run the offline versioned assistant registry simulator:
   ```bash
   python code/01_assistant_management.py
   ```
3. Study the `langgraph-sdk` versioning, schema inspection, and rollback workflows in sections 8–10 of `notes.md`.
4. Review [references.md](./references.md) and proceed to [04-thread-and-run-management](../04-thread-and-run-management/README.md).

## Expected Outcomes

After completing this lesson, you will be able to:

- Host dozens of specialized customer or department assistants atop a single deployed graph image.
- Promote prompt, tool-set, and model updates safely with immutable versions and instant `set_latest()` rollback.
- Discover and enforce input/config JSON schemas dynamically in client applications.

## Official Documentation

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

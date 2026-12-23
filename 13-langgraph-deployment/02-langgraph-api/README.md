# 02 — LangGraph API

> Part of [13 — LangGraph Deployment](../README.md).

## Overview

The **LangGraph API** is the standardized HTTP/JSON and Server-Sent Events (SSE) interface exposed by LangGraph Server (and **LangSmith Deployment**), aligned with the **Agent Protocol**. Rather than inventing ad-hoc `/chat` endpoints for each agent, it defines uniform resources for **Assistants**, **Threads**, **Runs**, **Crons**, **Store**, and **System Info/Health**, paired with strongly typed Python (`langgraph-sdk`) and JS/TS SDKs.

## Learning Objectives

- Navigate the full Agent Protocol REST surface (assistants, threads, runs, crons, store, info/health) and choose between stateless vs. stateful runs.
- Parse and produce Server-Sent Events (SSE) frames across streaming modes (`values`, `updates`, `messages`, `messages-tuple`, `custom`, `events`, `debug`).
- Use `langgraph-sdk` (`get_client` / `get_sync_client`) for CRUD operations, streaming, pagination, headers, and custom auth injection.
- Handle HTTP errors, idempotency, cursor/offset pagination, and CORS safely in web and backend clients.

## Prerequisites

- Completion of [01-langgraph-server](../01-langgraph-server/README.md) (`langgraph.json`, `langgraph dev`/`up`).
- Familiarity with HTTP verbs, REST status codes, JSON, SSE (`text/event-stream`), and Python `async`/`await`.

## Concepts Covered

- Agent Protocol resource model (`/assistants`, `/threads`, `/runs`, `/crons`, `/store`, `/ok`, `/info`)
- Streaming vs. Wait vs. Background run endpoints
- SSE wire format (`id:`, `event:`, `data:`) and reconnection via `Last-Event-ID`
- Multi-mode streaming (`stream_mode=["updates", "messages", "custom"]`)
- Authentication headers (`X-Api-Key`, `Authorization: Bearer ...`) and `@auth.authenticate` / resource handlers
- Pagination (`limit`, `offset`, `sort_by`, `sort_order`), metadata filtering, and `Idempotency-Key` semantics
- Error status mapping (`400`, `401`, `403`, `404`, `409`, `422`, `429`, `500`, `503`)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering REST/SSE endpoints, SDK usage, auth, pagination, and interview Q&As |
| [code/01_langgraph_api.py](./code/01_langgraph_api.py) | Runnable offline Agent Protocol router, SSE encoder/decoder, pagination helper, and auth middleware simulator |
| [references.md](./references.md) | Curated official docs, API references, and Current (`>=1.0.0`) vs. Deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to map every Agent Protocol endpoint group and SSE frame rule.
2. Run the offline API & SSE protocol simulator:
   ```bash
   python code/01_langgraph_api.py
   ```
3. Inspect the `langgraph-sdk` streaming and custom auth examples in sections 8–10 of `notes.md`.
4. Review [references.md](./references.md) and continue to [03-assistant-management](../03-assistant-management/README.md).

## Expected Outcomes

After completing this lesson, you will be able to:

- Design API integrations against LangGraph Server using either raw HTTP/SSE or `langgraph-sdk`.
- Properly multiplex and parse multiple `stream_mode` event streams in frontend and backend consumers.
- Enforce tenant-scoped auth and predictable error handling across all Agent Protocol endpoints.

## Official Documentation

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

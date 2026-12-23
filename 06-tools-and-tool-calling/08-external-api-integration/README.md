# 08 — External API Integration

> Part of [06 — Tools & Tool Calling](../README.md).

## Overview

The ultimate payoff of tool calling is connecting LangGraph workflows to **real external systems**: REST/GraphQL APIs, SaaS webhooks, internal microservices, and standardized **MCP (Model Context Protocol)** servers. This lesson teaches how to wrap external HTTP APIs safely—covering timeouts, injected credentials, HTTP status handling (404/429/5xx), response normalization (shrinking huge JSON payloads for the LLM), offline mock-transport testing, and connecting MCP servers via `langchain-mcp-adapters`.

## Learning Objectives

- Build clean, testable API client wrappers decoupled from `@tool` functions using dependency/transport injection.
- Normalize noisy external JSON payloads into compact summaries + optional `artifact` payloads.
- Enforce HTTP timeouts, rate-limit handling (429), and auth-token isolation (never exposing API keys in tool schemas).
- Test external API tools completely offline using deterministic mock HTTP handlers.
- Understand when to replace custom REST tool wrappers with **MCP servers** via `langchain-mcp-adapters`.

## Prerequisites

- [02 — Creating Custom Tools](../02-creating-custom-tools/README.md).
- [07 — Tool Error Handling](../07-tool-error-handling/README.md).

## Concepts Covered

- Layered API tool architecture (`@tool` → service adapter → HTTP client with timeout/auth).
- Mock HTTP transport pattern (zero-network unit & CI testing).
- Response normalization & token budgeting (`content` vs `artifact`).
- Handling HTTP 404, 429 (`Retry-After`), 5xx, and timeouts gracefully.
- Idempotency keys for mutating `POST` requests.
- Model Context Protocol (MCP) & `langchain-mcp-adapters`.

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Complete 19-section guide covering external API tools, security, resilience & MCP |
| [code/01_external_api_integration.py](./code/01_external_api_integration.py) | Runnable offline example with mocked HTTP transport, auth injection, status handling, response normalization, and `StateGraph` |
| [references.md](./references.md) | Official docs including MCP adapters and current vs deprecated APIs |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on layered architecture, response normalization, and MCP.
2. Run [01_external_api_integration.py](./code/01_external_api_integration.py).
4. Proceed to the next module: [07 — Building AI Agents](../../07-building-ai-agents/README.md).

## Running the Example

```powershell
python 06-tools-and-tool-calling/08-external-api-integration/code/01_external_api_integration.py
```

> Runs completely offline using an in-memory mock HTTP handler—no API keys or internet access required. Requires `langgraph>=1.0.0` and `langchain>=1.0.0`.

## Exercises Overview & Expected Outcomes

- **Beginner:** Add a mocked `GET /repos/{owner}/{repo}/releases/latest` endpoint and tool wrapper.
- **Intermediate:** Handle HTTP `429 Too Many Requests` with `Retry-After` header parsing and bounded retry.
- **Advanced:** Add a `POST` tool sending an `Idempotency-Key` header and verify retries never create duplicate records.

## Official Documentation

- [LangChain MCP Documentation](https://docs.langchain.com/oss/python/langchain/mcp)
- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)

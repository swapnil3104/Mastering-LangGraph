# 05 — Personal AI Assistant

> Part of [15 — Real-World Projects](../README.md).

## Overview

A cross-session **Personal AI Assistant** built with LangGraph combining **long-term semantic/episodic memory (`InMemoryStore`)**, **MCP-style tool routing** (mock calendar, task/reminder, and notes servers), immutable user identity via `context_schema` + `Runtime`, and **human-in-the-loop (`interrupt()`) confirmation** before destructive or external actions (such as deleting calendar events or sending emails).

## Learning Objectives

- Distinguish short-term thread checkpoints (`InMemorySaver`) from cross-session long-term memory (`InMemoryStore`).
- Read and write user-namespaced memories cleanly via `runtime.store` inside nodes.
- Route requests across MCP-style tool adapters (`calendar`, `reminders`, `notes`, `preferences`, `memory_qa`).
- Enforce explicit `interrupt()` confirmation before mutating/destructive external actions.

## Prerequisites

- Familiarity with `StateGraph`, `Command`, `interrupt()`, `context_schema`, `Runtime`, and `InMemoryStore`.
- Python 3.10+ and `langgraph>=1.0.0` (only needed to run the script; no API keys or network required).

## Concepts & Patterns Used

- **Namespaced Long-Term Memory:** `("users", user_id, "preferences")` and `("users", user_id, "episodes")` persist across completely different `thread_id` sessions.
- **MCP-Style Tool Registry:** Mock tool adapters (`calendar_mcp`, `tasks_mcp`, `notes_mcp`) mirror production Model Context Protocol tool calls.
- **Action Risk Gate (`interrupt()`):** Read-only tools and preference saves execute immediately; external/destructive actions (`cancel_event`, `send_email`) pause for explicit user confirmation.
- **Runtime Dependency Injection:** `AssistantContext(user_id=..., timezone=...)` isolates tenant/user scoping from mutable prompt state.

## Project Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Full memory + MCP blueprint, Mermaid diagram, production notes, and interview Q&A |
| [code/01_personal_ai_assistant.py](./code/01_personal_ai_assistant.py) | Offline-runnable multi-session assistant using `InMemoryStore`, `InMemorySaver`, and `interrupt()` |
| [references.md](./references.md) | Curated official LangGraph persistence/memory docs and v1 migration notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to internalize the checkpointer vs. `BaseStore` split and memory namespace design.
2. Inspect [code/01_personal_ai_assistant.py](./code/01_personal_ai_assistant.py) across Session 1 (`thread-a`), Session 2 (`thread-b` recalling Session 1 preferences), and Session 3 (HITL cancel confirmation).
3. Run the script locally and verify all assertions pass.

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 15-real-world-projects/05-personal-ai-assistant/code/01_personal_ai_assistant.py
```

## Expected Outcomes

- Session 1 stores a user preference (`focus_hours: "09:00-12:00"`) into `InMemoryStore`.
- Session 2 on a brand-new `thread_id` retrieves that preference from `InMemoryStore` and personalizes scheduling advice.
- Session 3 intercepts a destructive calendar cancellation with `interrupt()`, resumes on confirmation, executes the cancellation, and logs an episodic memory entry.

## Official Documentation

- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

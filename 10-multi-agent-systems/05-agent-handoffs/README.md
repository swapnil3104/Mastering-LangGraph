# 05 — Agent Handoffs

> ← [04 — Network of Agents](../04-network-of-agents/README.md) • [Module Home](../README.md) • [06 — Agent Communication](../06-agent-communication/README.md) →

## Overview

**Agent Handoffs** are the atomic transition mechanic behind every collaborating multi-agent team. This lesson focuses on transferring **control, ownership, context, and valid message protocol** safely across LangGraph agents using `Command`, `HandoffRecord` payloads, `InjectedToolCallId` tool-message hygiene, and immutable `return_stack` call-and-return patterns.

## Learning Objectives

- Execute atomic state + routing handoffs via `Command(update=..., goto=..., graph=Command.PARENT)`.
- Prevent dangling `tool_call_id` API errors in tool-triggered handoffs using `InjectedToolCallId` and `ToolMessage`.
- Build **warm handoffs** with concise `HandoffRecord` summaries instead of cold or bloated transfers.
- Implement immutable **call-and-return** handoffs with `return_stack` and bounded `max_handoffs` guards.

## Prerequisites

- [04 — Network of Agents](../04-network-of-agents/README.md)
- Familiarity with `Command`, `TypedDict`, and LangChain tool-calling message pairs (`AIMessage` / `ToolMessage`).

## Concepts Covered

- Warm vs. cold handoffs and structured `HandoffRecord` payloads
- Protocol-safe handoff tool factory (`InjectedToolCallId` + `ToolMessage`)
- Call-and-return semantics with immutable `return_stack`
- Handoff budget enforcement and fallback termination
- `graph=Command.PARENT` scoping rules for subgraph handoff tools

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering handoff mechanics, sequence diagram, tool hygiene, and interview Q&As |
| [code/01_agent_handoffs.py](./code/01_agent_handoffs.py) | Runnable offline demo with warm handoffs, `return_stack` call-and-return, protocol hygiene check, and budget cap |
| [references.md](./references.md) | Official docs and current vs. deprecated API matrix |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–6 to master handoff mechanics and `ToolMessage` pairing.
2. Run [code/01_agent_handoffs.py](./code/01_agent_handoffs.py) and trace the `return_stack` push/pop lifecycle.
3. Study Sections 8 and 14 to avoid common `Command.PARENT` and mutation bugs.

## Run the Example

```bash
python 10-multi-agent-systems/05-agent-handoffs/code/01_agent_handoffs.py
```

*(Requires `langgraph >= 1.0.0`. Zero API keys or network required.)*

## Exercises Overview & Expected Outcomes

Exercises progress from adding a `HandoffRecord` validator helper (Beginner), to implementing a 2-level nested `return_stack` consultation with depth cap (Intermediate), to writing an automated protocol-hygiene checker that detects orphan `tool_call_id` entries across handoffs (Advanced).

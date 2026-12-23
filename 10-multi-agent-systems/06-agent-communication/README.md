# 06 — Agent Communication

> ← [05 — Agent Handoffs](../05-agent-handoffs/README.md) • [Module Home](../README.md) • [07 — Parallel Agents](../07-parallel-agents/README.md) →

## Overview

Most production multi-agent bugs stem from **communication hygiene**, not weak models. This lesson teaches you to design strict, token-efficient communication channels in LangGraph using **structured message envelopes**, **pure idempotent reducers**, **role-based inbox filtering**, **`input_schema` / `output_schema` boundaries**, and **`context_schema`** runtime injection.

## Learning Objectives

- Distinguish shared state, private state, `input_schema`/`output_schema`, and immutable `context_schema`.
- Implement a pure, order-preserving deduplicating reducer keyed by `msg_id`.
- Enforce least-privilege visibility so internal alerts/scratchpads never reach customer-facing agents.
- Inject tenant metadata and runtime dependencies cleanly via `Runtime[AppContext]`.

## Prerequisites

- [05 — Agent Handoffs](../05-agent-handoffs/README.md)
- Familiarity with `TypedDict`, `Annotated` reducers, and `StateGraph`.

## Concepts Covered

- Context rot and `O(N²)` full-history token blowup
- `MessageEnvelope` contracts with `visibility` tags
- Pure vs. impure reducers and retry idempotency
- `input_schema` / `output_schema` encapsulation
- `context_schema` + `Runtime[Ctx]` vs. persisted checkpoint state

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering communication architecture, Mermaid diagram, reducers, context engineering, and interview Q&As |
| [code/01_agent_communication.py](./code/01_agent_communication.py) | Runnable offline demo featuring `input_schema`/`output_schema`, dedup reducer, inbox visibility filter, and `context_schema` |
| [references.md](./references.md) | Official docs and current vs. deprecated API matrix |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–6 to understand the three layers of communication boundaries.
2. Run [code/01_agent_communication.py](./code/01_agent_communication.py) and inspect the filtered views and public output keys.
3. Review Sections 8 and 14 for pure reducer rules and `context_schema` usage.

## Run the Example

```bash
python 10-multi-agent-systems/06-agent-communication/code/01_agent_communication.py
```

*(Requires `langgraph >= 1.0.0`. Zero API keys or network required.)*

## Exercises Overview & Expected Outcomes

Exercises cover adding a token-budget trimmer to `select_inbox()` (Beginner), enforcing TTL/staleness expiry on envelopes in the reducer (Intermediate), and building a schema-isolated redaction filter that strips PII before cross-agent delivery (Advanced).

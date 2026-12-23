# 04 — Tool Approval

> Part of [09 — Human-in-the-Loop](../README.md).

## Overview

When an AI agent proposes tool calls—reading knowledge bases, sending customer emails, issuing refunds, or deleting records—**blind execution** creates severe operational risk. **Tool Approval** inserts a policy-driven HITL gate between planning a tool call and executing it: safe read-only tools execute automatically, while sensitive write tools pause via `interrupt()` so a human can **approve**, **edit arguments**, **reject with feedback**, or **substitute** a safer call.

## Learning Objectives

- Classify agent tools into **auto-approved (safe/read-only)** vs **approval-required (mutating/high-risk)** tiers.
- Intercept pending tool calls and expose exact tool names, arguments, and rationale via `interrupt()`.
- Support all three canonical tool-review actions: `approve`, `edit`, and `reject` (with feedback).
- Prevent duplicate tool execution caused by node replay and validate edited arguments before running tools.

## Prerequisites

- [01 — Human-in-the-Loop Fundamentals](../01-human-in-the-loop-fundamentals/README.md) through [03 — Approval Workflows](../03-approval-workflows/README.md).
- Basic understanding of tool-calling agent loops (plan → execute tool → observe → respond).

## Concepts Covered

- Risk-tiered tool gating (`SAFE_TOOLS` vs `SENSITIVE_TOOLS`)
- Approve, edit-arguments, and reject-with-feedback semantics
- Returning synthetic tool-rejection observations so an agent can adapt gracefully
- Argument validation and allow-list enforcement after human edits
- Separating tool review from tool execution to prevent double firing

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering tool-approval architecture, edit/reject contracts, replay safety, diagrams, and Q&As |
| [code/01_tool_approval.py](./code/01_tool_approval.py) | Runnable offline simulated agent planner gating `search_kb`, `issue_refund`, and `send_email` with approve/edit/reject |
| [references.md](./references.md) | Curated docs and Current (`>=1.0.0`) vs Deprecated API table |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on *How It Works Internally* and *Common Mistakes*.
2. Run [code/01_tool_approval.py](./code/01_tool_approval.py) to trace auto-execution, argument editing, and rejection feedback.
4. Proceed to [05 — State Modification](../05-state-modification/README.md).

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 09-human-in-the-loop/04-tool-approval/code/01_tool_approval.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add an allow-list guard preventing edited refund amounts from exceeding the original invoice total.
- **Intermediate:** Support dynamic parameter-based gating (e.g., `issue_refund` auto-approves under `$50` and pauses above `$50`).
- **Advanced:** Batch-review a list of multiple proposed tool calls and return per-call approve/edit/reject decisions.

After this lesson, you will be able to safely put tool-using agents in front of real external APIs.

## Official Documentation Links

- [LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

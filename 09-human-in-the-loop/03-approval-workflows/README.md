# 03 — Approval Workflows

> Part of [09 — Human-in-the-Loop](../README.md).

## Overview

Real-world human approvals are rarely just a one-shot yes/no check. Reviewers often need to **approve**, **reject**, **request revisions** (looping back to a drafting node with feedback), or **escalate** to a senior approver—all while maintaining a strict **retry cap** and an **append-only audit trail**. This lesson shows how to build clean, bounded approval state machines in `langgraph>=1.0.0` using `interrupt()` combined with `Command(goto=..., update=...)`.

## Learning Objectives

- Design structured multi-outcome approval workflows (`approve`, `revise`, `reject`, `escalate`).
- Route cleanly from a review node using `Command(goto=..., update=...)` with explicit `Literal` return type hints.
- Enforce bounded revision loops (`max_revisions`) so workflows never cycle indefinitely.
- Capture reviewer identity, rationale, and revision history in an auditable state field.

## Prerequisites

- [01 — Human-in-the-Loop Fundamentals](../01-human-in-the-loop-fundamentals/README.md) and [02 — Interrupts](../02-interrupts/README.md).
- Familiarity with conditional routing and `Annotated[list[str], operator.add]` reducers.

## Concepts Covered

- Multi-outcome decision schemas (`approve` / `revise` / `reject` / `escalate`)
- Using `Command(goto=..., update=...)` for coupled state-update + routing
- Bounded revision loops with automatic escalation or termination
- Self-contained review payloads (draft text, version number, prior feedback)
- Append-only audit trail design

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering approval state machines, `Command(goto=...)`, bounded loops, diagrams, and Q&As |
| [code/01_approval_workflows.py](./code/01_approval_workflows.py) | Runnable offline document-publication approval workflow with `approve`, `revise`, `reject`, and bounded max-revision escalation |
| [references.md](./references.md) | Official LangGraph docs and Current (`>=1.0.0`) vs Deprecated API guide |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to learn how `Command(goto=..., update=...)` simplifies approval graphs.
2. Run and trace [code/01_approval_workflows.py](./code/01_approval_workflows.py) across revise → approve, reject, and max-revision escalation scenarios.
4. Move on to [04 — Tool Approval](../04-tool-approval/README.md).

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 09-human-in-the-loop/03-approval-workflows/code/01_approval_workflows.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add an optional reviewer `edited_body` field allowing direct approve-with-edits in one step.
- **Intermediate:** Implement a two-stage sequential approval chain (`editor` → `legal`).
- **Advanced:** Add SLA metadata (`deadline_iso`, `priority`) and an escalation handler that notifies a simulated VP queue.

After this lesson, you will be able to model virtually any enterprise sign-off process directly in LangGraph.

## Official Documentation Links

- [LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

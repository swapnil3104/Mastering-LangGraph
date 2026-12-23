# 02 — Customer Support Agent

> Part of [15 — Real-World Projects](../README.md).

## Overview

A production-style **AI Customer Support Agent** combining PII redaction, intent classification, policy/KB retrieval, order lookup, risk-tiered refund handling, **human-in-the-loop (`interrupt()`) approval** for high-value refunds, and structured ticket escalation.

## Learning Objectives

- Implement a deterministic PII scrubbing gate before messages reach classification or LLM nodes.
- Route multi-intent conversations cleanly using `Command(goto=..., update=...)`.
- Inject immutable tenant/policy thresholds (for example, `auto_refund_limit`) via `context_schema` and `Runtime`.
- Pause execution with `interrupt()` for manager refund approval and resume cleanly with `Command(resume=...)` using `InMemorySaver`.

## Prerequisites

- Understanding of `StateGraph`, `Command`, `interrupt()`, checkpointers, and `context_schema`.
- Python 3.10+ and `langgraph>=1.0.0` (only required to run the script; no API keys or network needed).

## Concepts & Patterns Used

- **Pre-processing Guardrail:** Redact emails, credit cards, and phone numbers prior to reasoning/logging.
- **Dynamic Routing (`Command`):** Single node updates state and selects the next destination atomically.
- **Policy-as-Context:** `SupportContext` passed at invocation (`context=...`) holds `auto_refund_limit` and `tenant_name`.
- **Human-in-the-Loop (HITL):** Refunds exceeding `auto_refund_limit` pause via `interrupt()` and resume only upon explicit human decision (`approved: bool`, `reviewer: str`).
- **Idempotent Side Effects:** Mock refund transaction ID is generated only *after* `interrupt()` returns approved.

## Project Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Full architecture blueprint, Mermaid diagram, HITL semantics, production notes, and interview Q&A |
| [code/01_customer_support_agent.py](./code/01_customer_support_agent.py) | Offline-runnable capstone covering auto-refund, HITL-approved refund, and rejected/escalated paths |
| [references.md](./references.md) | Curated official LangGraph docs, API references, and v1 migration notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md), paying close attention to `interrupt()` re-execution rules and side-effect placement.
2. Walk through [code/01_customer_support_agent.py](./code/01_customer_support_agent.py) comparing the auto-approved low-value refund against the interrupted high-value refund.
3. Run the script locally and verify all three support flows pass their assertions.

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 15-real-world-projects/02-customer-support-agent/code/01_customer_support_agent.py
```

## Expected Outcomes

- Automatically scrubs raw PII before downstream routing and logging.
- Auto-approves refunds at or below the tenant limit (`$50.00`) without pausing.
- Pauses high-value refunds (`$120.00`), surfaces structured review context via `__interrupt__`, resumes cleanly on `Command(resume=...)`, and routes rejections to human ticket escalation.

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

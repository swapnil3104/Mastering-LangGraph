# 07 — Real-World Examples

> Part of [09 — Human-in-the-Loop](../README.md).

## Overview

This capstone subtopic integrates every Human-in-the-Loop technique from the module into **production-ready architectural blueprints**: risk-tiered financial refund authorization, multi-turn clarification loops, compliance/editorial approval chains, idempotent external ledger execution, and an end-to-end production readiness checklist.

## Learning Objectives

- Combine **risk tiers**, **clarification interrupts**, **approve/edit/reject gates**, **bounded loops**, and **idempotent execution** inside a single coherent graph.
- Design clean, UI-friendly `Interrupt.value` JSON schemas that decouple backend policy from frontend rendering.
- Apply a production HITL checklist covering persistence, RBAC, idempotency keys, observability, timeouts/SLAs, and graph versioning.

## Prerequisites

- Completion of subtopics [01](../01-human-in-the-loop-fundamentals/README.md) through [06](../06-resuming-execution/README.md).

## Concepts Covered

- Multi-stage Customer Refund & Escalation Pipeline (auto-approve → clarify → edit/approve → idempotent payout)
- Multi-turn clarification loop before proposing risky actions
- Content moderation / compliance publishing blueprint
- Idempotency keys preventing duplicate external mutations under retries or replays
- Production readiness checklist (checkpointer, authz, SLA escalation, observability, versioning)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section capstone guide featuring 3 real-world architectures, payload schemas, production checklist, and interview Q&As |
| [code/01_real_world_examples.py](./code/01_real_world_examples.py) | Runnable offline multi-stage Customer Refund & Escalation Pipeline combining every HITL pattern with idempotency assertions |
| [references.md](./references.md) | Curated official LangGraph docs and Current (`>=1.0.0`) vs Deprecated API guide |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to compare the three production architectures and review the checklist.
2. Run and trace [code/01_real_world_examples.py](./code/01_real_world_examples.py) through all four scenarios (auto-approve, missing-info clarification → edit → approve, rejection, and idempotent replay check).
4. Proceed to [10 — Multi-Agent Systems](../../10-multi-agent-systems/README.md).

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 09-human-in-the-loop/07-real-world-examples/code/01_real_world_examples.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add a VIP customer policy rule raising the auto-approval cap from `$50` to `$100` for `tier == "vip"`.
- **Intermediate:** Add a second-stage `finance_director_review` gate whenever a refund exceeds `$500`.
- **Advanced:** Build a **Compliance Publishing Pipeline** combining draft generation, parallel Legal + Brand interrupts, and an idempotent publish node.

After completing this lesson, you will be ready to architect, implement, and ship enterprise-grade HITL LangGraph systems.

## Official Documentation Links

- [LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)

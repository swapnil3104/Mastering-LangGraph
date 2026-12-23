# 09 — Agent Supervision

> Part of [07 — Building AI Agents](../README.md).

## Overview

As agents gain more capabilities, letting a single unbounded worker handle billing, policy checks, and customer responses increases risk and reduces clarity. **Agent Supervision** introduces a **supervisor / oversight layer** that **routes requests to specialized workers**, **enforces policy checks**, **tracks delegation counts**, and **escalates high-risk actions** for human approval or safe rejection.

## Learning Objectives

- Implement a **Supervisor ↔ Specialist Workers** hub-and-spoke graph using `Command` routing.
- Enforce **escalation and human-approval gates** for sensitive actions (e.g., refunds above a threshold).
- Track **delegation budgets** so a supervisor cannot ping-pong between workers indefinitely.
- Understand how `interrupt()` / `HumanInTheLoopMiddleware` pauses execution safely in production.

## Prerequisites

- [04 — Custom Agent](../04-custom-agent/README.md)
- [05 — Agent Loops](../05-agent-loops/README.md)
- Python 3.10+ and `langgraph>=1.0.0`

## Concepts Covered

- Hub-and-spoke Supervisor routing
- Specialist workers (billing, technical, policy/compliance)
- Risk-based escalation & human-in-the-loop (HITL) gates
- Delegation step caps (`max_steps`)
- Audit trail logging for every routing decision

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide to supervisory routing, risk gates, HITL concepts, and interview Q&A |
| [code/01_agent_supervision.py](./code/01_agent_supervision.py) | Offline Supervisor delegating to billing/tech workers with high-risk escalation gate |
| [references.md](./references.md) | Official LangGraph/LangChain docs and HITL references |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to understand hub-and-spoke oversight and escalation.
2. Run [code/01_agent_supervision.py](./code/01_agent_supervision.py) to test low-risk routing, multi-worker handoff, and high-risk escalation.

## Running the Example

```bash
python code/01_agent_supervision.py
```

*(Requires `langgraph>=1.0.0`. Runs completely offline with zero API keys.)*

## Exercises Overview & Expected Outcomes

- **Beginner:** Add a `sales_worker` specialist and update supervisor routing rules to cover pricing inquiries.
- **Intermediate:** Enforce a rule forbidding any single worker from executing more than twice per run.
- **Advanced:** Add a `risk_reviewer` node that approves low-dollar refunds automatically and flags refunds `>= $500` for human escalation.

## Official Documentation

- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API (`Command`, interrupts)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Agents (`HumanInTheLoopMiddleware`)](https://docs.langchain.com/oss/python/langchain/agents)

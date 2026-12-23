# 04 — Network of Agents

> ← [03 — Hierarchical Agents](../03-hierarchical-agents/README.md) • [Module Home](../README.md) • [05 — Agent Handoffs](../05-agent-handoffs/README.md) →

## Overview

The **Network of Agents** pattern removes the central bottleneck and empowers peer specialists to transfer control **directly to one another** using `Command(goto=...)`. It excels in conversational multi-domain workflows requiring low hop latency and sticky multi-turn ownership — provided you guard aggressively against ping-pong oscillations.

## Learning Objectives

- Architect a decentralized peer mesh with restricted neighbor whitelists (`Command[Literal[...]]`).
- Implement sticky routing via `active_agent` tracking across multi-turn sessions.
- Build reusable **ping-pong cycle detection** and `max_hops` guards with a graceful `fallback` terminator.
- Know when a network beats a supervisor — and when to fall back to centralized control.

## Prerequisites

- [02 — Supervisor Pattern](../02-supervisor-pattern/README.md)
- [03 — Hierarchical Agents](../03-hierarchical-agents/README.md)

## Concepts Covered

- Peer-to-peer mesh / swarm topology
- Direct `Command(goto=...)` transfers vs. hub-and-spoke bouncing
- Edge-pair ping-pong guards and hop budgets
- Sticky routing with `active_agent` and distilled handoff notes
- Graceful fallback / human escalation termination

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering peer routing, guards, Mermaid topology, trade-offs, and interview Q&As |
| [code/01_network_of_agents.py](./code/01_network_of_agents.py) | Runnable offline 3-peer support network (`billing`, `tech`, `refunds`) with ping-pong guard and fallback escalation |
| [references.md](./references.md) | Official docs and current vs. deprecated API guide |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–6 to contrast mesh vs. hub-and-spoke latency and risk.
2. Run [code/01_network_of_agents.py](./code/01_network_of_agents.py) and inspect all 4 tested scenarios.
3. Study Sections 8 and 14 carefully to internalize ping-pong detection patterns.

## Run the Example

```bash
python 10-multi-agent-systems/04-network-of-agents/code/01_network_of_agents.py
```

*(Requires `langgraph >= 1.0.0`. Zero API keys or network required.)*

## Exercises Overview & Expected Outcomes

Exercises progress from adding a `fraud` peer with restricted neighbor edges (Beginner), to allowing a bounded round-trip only when new progress state is produced (Intermediate), to simulating a multi-turn sticky-routing conversation using `InMemorySaver` (Advanced).

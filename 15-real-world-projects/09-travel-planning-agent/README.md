# 09 — Travel Planning Agent

> Part of [15 — Real-World Projects](../README.md).

## Overview

A constraint-aware **Travel Planning & Booking Agent** built with LangGraph. It loads traveler preferences from cross-session memory (`InMemoryStore`), fans out parallel availability searches for **flights**, **hotels**, and **activities** via `Send`, solves hard budget and schedule constraints, runs a bounded **re-plan loop** when an initial bundle exceeds the user's budget, drafts a day-by-day itinerary, pauses with **`interrupt()`** for explicit booking confirmation (with zero charges prior to approval!), and issues idempotent confirmation IDs.

## Learning Objectives

- Combine parallel `Send` provider search with deterministic constraint optimization (budget & schedule conflicts).
- Build a bounded **re-plan / downgrade loop** that swaps expensive options automatically before asking the user to raise budget.
- Read traveler preferences (`seat_pref`, `pace`, `hotel_style`) from `InMemoryStore` via `Runtime`.
- Gate real-world bookings behind `interrupt()` and generate idempotent reservation references afterward.

## Prerequisites

- Familiarity with `StateGraph`, `Send`, `Command`, `interrupt()`, `InMemoryStore`, and `InMemorySaver`.
- Python 3.10+ and `langgraph>=1.0.0` (only needed to run the script; no API keys or network required).

## Concepts & Patterns Used

- **Parallel Provider Fan-Out (`Send`):** Queries `flights`, `hotels`, and `activities` concurrently.
- **Deterministic Constraint Solver:** Computes exact `flight + hotel * nights + activities` total in Python and checks budget + daily slot capacity.
- **Bounded Re-plan Loop:** If over budget, downgrades to the next cheaper tier (`tier_index += 1`) up to `max_replans`.
- **Idempotent Booking Gate (`interrupt()`):** Pauses with itemized pricing; executes reservations *only* after approval using deterministic SHA-256 confirmation IDs.

## Project Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Full constraint-planning blueprint, Mermaid diagram, saga/compensation notes, and interview Q&A |
| [code/01_travel_planning_agent.py](./code/01_travel_planning_agent.py) | Offline-runnable trip planner with `Send`, `InMemoryStore`, re-plan loop, and booking HITL |
| [references.md](./references.md) | Curated official LangGraph docs and v1 migration notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to understand constraint solving, re-planning, and booking idempotency/compensation.
2. Inspect [code/01_travel_planning_agent.py](./code/01_travel_planning_agent.py) tracing how the `$1,200` budget automatically triggers a downgrade pass.
3. Run the script locally and verify the itinerary, preference personalization, and booking confirmation assertions.

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 15-real-world-projects/09-travel-planning-agent/code/01_travel_planning_agent.py
```

## Expected Outcomes

- Loads the traveler's saved `"window"` seat preference from `InMemoryStore`.
- Detects that the initial luxury flight+hotel bundle (`$1,680`) exceeds the `$1,200` budget, re-plans automatically to `$1,040`, pauses at `interrupt()` with the itemized quote, and issues deterministic reservation IDs after approval.

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

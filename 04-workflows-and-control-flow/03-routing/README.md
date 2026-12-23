# 03 — Routing

> Part of [04 — Workflows & Control Flow](../README.md).

## Overview

**Routing** generalizes conditional branching into a clean **classifier → specialist dispatcher** architecture. An upstream classifier node categorizes an incoming request (intent, language, domain, urgency, or confidence level) into a structured route label, and a conditional edge dispatches it to exactly one specialized handler—with a dedicated fallback route for ambiguous or low-confidence inputs.

## Learning Objectives

- Design the canonical **Classifier → Router → Specialist → Finalizer** architecture.
- Use structured classification metadata (`route`, `confidence`, `route_reason`) rather than ad-hoc string matching inside routers.
- Implement confidence thresholds and safe fallback handlers for unknown or ambiguous intents.
- Distinguish deterministic keyword/rule routers from LLM structured-output routers while keeping graph topology identical.
- Verify route coverage across every specialist handler and fallback case.

## Prerequisites

- [02 — Conditional Workflows](../02-conditional-workflows/README.md) (`add_conditional_edges`, `path_map`, `Literal`).
- Familiarity with dataclasses or `TypedDict` schemas.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Intent/task classification node vs pure routing function
- Multi-way dispatch tables (`path_map`)
- Confidence-gated fallback routing
- Deterministic rule-based routing vs model-based routing (swappable classifier)
- Avoiding handler overlap and priority-order bugs
- Audit logging of classification decisions

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering multi-way routing, confidence gating, Mermaid diagrams, pitfalls, and interview Q&A |
| [code/01_routing.py](./code/01_routing.py) | Runnable offline zero-API-key example: customer-support ticket router dispatching to billing, technical, sales, and fallback handlers |
| [references.md](./references.md) | Curated official LangGraph docs, API references, and v1.0 API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to master the separation between *classification*, *dispatch*, and *specialist execution*.
2. Run [code/01_routing.py](./code/01_routing.py) and inspect how ambiguous/low-confidence tickets trigger the fallback specialist.
4. Continue to [04 — Parallel Execution](../04-parallel-execution/README.md) or compare node-driven routing in [08 — Command API](../08-command-api/README.md).

## Running the Example

```bash
python code/01_routing.py
```

Or from the repository root:

```bash
python 04-workflows-and-control-flow/03-routing/code/01_routing.py
```

## Exercises Overview & Expected Outcomes

Exercises guide you from adding a new specialist route (Beginner), to implementing a two-tier hierarchical router (Intermediate), to building a pluggable hybrid rule-then-classifier router with precision/tie-breaking tests (Advanced).

## Official Documentation Links

- [Workflows and Agents Guide — Routing](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

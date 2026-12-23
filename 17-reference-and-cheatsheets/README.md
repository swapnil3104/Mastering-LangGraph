# 17 — Reference & Cheatsheets

Scan-friendly, production-ready reference guides for daily LangGraph engineering, debugging, architecture reviews, and interview preparation. All API snippets target **`langgraph >= 1.0.0`** and **`langchain >= 1.0.0`**.

## Learning Objectives

- Quickly look up `StateGraph`, `CompiledStateGraph`, reducer, `Command`, `Send`, and `interrupt` signatures.
- Diagnose common compilation, parallel state update, recursion, and checkpointing errors.
- Distinguish current v1.0 APIs from deprecated v0.x tutorials.
- Access verified official LangGraph, LangChain, and LangSmith documentation links.

## Prerequisites

- Recommended alongside or after [Module 00 — Foundations](../00-foundations/README.md) through [Module 03 — Graph Construction](../03-graph-construction/README.md).
- Useful as a desktop companion during projects in [Module 15](../15-real-world-projects/README.md) and assessments in [Module 16](../16-practice-and-assessments/README.md).

## Cheatsheets & References Index

| # | File | Contents |
| :---: | :--- | :--- |
| 1 | [langgraph-cheatsheet.md](./langgraph-cheatsheet.md) | Core workflow pattern, reducers, `Command`, `Send`, `interrupt`, persistence, `context_schema`, streaming, `create_agent` |
| 2 | [graph-api-reference.md](./graph-api-reference.md) | `StateGraph` constructor, builder methods, `CompiledStateGraph` execution/inspection methods, v1.0 deprecation mapping |
| 3 | [state-management-reference.md](./state-management-reference.md) | `TypedDict` vs `dataclass` vs Pydantic, built-in/custom reducers, `add_messages` & `RemoveMessage`, schema isolation |
| 4 | [common-errors.md](./common-errors.md) | 16 frequent LangGraph errors, root causes, fixes, and debugging checklist |
| 5 | [useful-commands.md](./useful-commands.md) | `uv`/`venv`, `pytest`, `ruff`, `mypy`, `langgraph` CLI, env vars, and git safety checks |
| 6 | [glossary.md](./glossary.md) | Alphabetical quick-reference definitions of 40 core LangGraph terms |
| 7 | [official-documentation.md](./official-documentation.md) | Verified official docs, API references, Academy courses, and v1.0 versioning guidance |

## Instant API Snippet Card

```python
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command, Send, interrupt

# Build -> Compile -> Invoke -> Stream -> Inspect
# app = StateGraph(State).add_node(...).add_edge(START, ...).compile(checkpointer=InMemorySaver())
# app.invoke(inputs, config={"configurable": {"thread_id": "t1"}, "recursion_limit": 25})
# for chunk in app.stream(inputs, config=cfg, stream_mode="updates"): ...
# app.get_graph(xray=True).draw_mermaid()
```

## Official Documentation

- [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Graph API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)

## Navigation

- [Previous: 16 — Practice & Assessments](../16-practice-and-assessments/README.md) • [Back to Main README](../README.md)

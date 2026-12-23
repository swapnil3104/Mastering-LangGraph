# 01 — Introduction to LangGraph

> Build a rock-solid mental model of **LangGraph**, understand why production AI applications outgrow linear chains, and run your first offline stateful `StateGraph` workflow.

---

## 🎯 Overview

`01-introduction-to-langgraph` introduces the paradigm shift behind **LangGraph v1.0**: modeling AI applications as **typed, stateful, cyclic directed graphs** orchestrated by a Pregel-inspired runtime. Before writing complex multi-agent systems or LLM-backed routers, this lesson establishes the vocabulary (`State`, `Node`, `Edge`, `Reducer`, `Super-step`, `Checkpointer`), explains how LangGraph complements LangChain, and walks through a minimal zero-API-key runnable graph.

---

## 🎓 Learning Objectives

By the end of this lesson, you will be able to:

1. Define what LangGraph is and distinguish stateful graph orchestration from linear prompt chains.
2. Explain why production agents require **cycles, explicit state schemas, persistence, and human-in-the-loop (HITL)** pauses.
3. Map the core primitives (`State`, `Node`, `Edge`, `START`, `END`, `Reducer`, `Command`, `Checkpointer`) to concrete Python code.
4. Trace how LangGraph executes nodes in discrete Pregel-inspired **BSP super-steps** bounded by `recursion_limit`.
5. Run, inspect, and extend `code/01_langgraph_introduction.py` locally without any LLM API keys.

---

## 📋 Prerequisites

- Python `>= 3.11` with familiarity in type annotations (`TypedDict`, `Annotated`, `dict[str, Any]`).
- Basic understanding of directed graphs (nodes, edges, cycles) and Python functions.
- Optional: `langgraph>=1.0.0` installed to execute the demo locally (see [../02-environment-setup/README.md](../02-environment-setup/README.md)).

---

## 🧩 Concepts Covered

- Stateful orchestration vs stateless pipelines and black-box agent loops
- The three-primitive graph contract: **State**, **Nodes** (partial updates), and **Edges** (static and conditional)
- Built-in reducers (`add_messages`, `operator.add`) and overwrite vs merge semantics
- Pregel-inspired bulk synchronous parallel (BSP) super-steps and channel communication
- Short-term checkpointing (`InMemorySaver`) vs long-term memory stores
- LangGraph v1.0 API conventions (`StateGraph`, `START`, `END`, `MessagesState`, `context_schema`)

---

## 🗺️ Complete Lesson Navigation

Every file in `01-introduction-to-langgraph/` is listed below:

| File | Category | Description |
| :--- | :--- | :--- |
| [README.md](./README.md) | Index | Lesson overview, learning path, objectives, and run instructions |
| [notes.md](./notes.md) | Study Notes | Comprehensive 19-section study guide and interview prep companion |
| [what-is-langgraph.md](./what-is-langgraph.md) | Deep-Dive Guide | Definition, mental model, building blocks, and draft-reviewer mini-project |
| [why-langgraph.md](./why-langgraph.md) | Deep-Dive Guide | Failure modes of naive chains and motivations for stateful graphs |
| [langgraph-vs-langchain.md](./langgraph-vs-langchain.md) | Deep-Dive Guide | Side-by-side comparison, LCEL DAG vs `StateGraph`, and migration framework |
| [core-concepts.md](./core-concepts.md) | Deep-Dive Guide | Deep coverage of the 8 primitives, reducers, `Command`, `Send`, and `interrupt()` |
| [architecture-overview.md](./architecture-overview.md) | Deep-Dive Guide | Pregel super-steps, channels, checkpoint lifecycle, time travel, and durability |
| [code/01_langgraph_introduction.py](./code/01_langgraph_introduction.py) | Runnable Code | Minimal offline two-node `StateGraph` demo requiring no API keys |
| [references.md](./references.md) | References | Official documentation links and current vs deprecated API matrix |

---

## 🪜 Recommended Learning Sequence

1. Read [notes.md](./notes.md) for the consolidated end-to-end overview and Mermaid execution diagram.
2. Explore the five preserved deep-dive guides in order:
   - [what-is-langgraph.md](./what-is-langgraph.md) → [why-langgraph.md](./why-langgraph.md) → [langgraph-vs-langchain.md](./langgraph-vs-langchain.md) → [core-concepts.md](./core-concepts.md) → [architecture-overview.md](./architecture-overview.md)
3. Inspect and execute [code/01_langgraph_introduction.py](./code/01_langgraph_introduction.py).
5. Review [references.md](./references.md) to confirm LangGraph v1.0 API conventions.

---

## ▶️ Run the Example

From the repository root (with `langgraph>=1.0.0` installed in your virtual environment):

```bash
python 00-foundations/01-introduction-to-langgraph/code/01_langgraph_introduction.py
```

---

## 🏋️ Exercises Overview & Expected Outcomes

The exercises in `exercises/` *(omitted in current layout)* progress across three levels:

- **Beginner:** Identify cyclic-graph use cases and extend the starter graph with a third `finalize` node.
- **Intermediate:** Add conditional branching (`route_by_length`) and visualize the compiled topology with `draw_mermaid()`.
- **Advanced:** Build a bounded self-correction loop using a `TypedDict` counter, a reducer (`operator.add`), and `InMemorySaver` checkpoint history inspection.

Completing them ensures you can translate real workflow requirements into typed schemas, pure node updates, and inspectable graph topologies.

---

## 📖 Official Documentation Links

- [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Using the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

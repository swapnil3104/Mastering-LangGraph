# 04 — First LangGraph Program

> Build, compile, visualize, stream, and execute your first complete **LangGraph v1.0** program locally—offline, deterministic, and with zero API keys required.

---

## 🎯 Overview

`04-first-langgraph-program` turns foundational theory into muscle memory. You will walk through the classic four-step LangGraph rhythm—**Define State → Write Nodes → Wire the Graph → Compile & Invoke**—using [`code/01_hello_langgraph.py`](./code/01_hello_langgraph.py). Once the baseline linear graph clicks, you will visualize its Mermaid topology, stream node-level deltas, and extend it with conditional branching and thread memory.

For an expanded walkthrough including a multi-turn LLM chatbot preview, see the companion deep-dive guide [../02-environment-setup/first-langgraph-program.md](../02-environment-setup/first-langgraph-program.md).

---

## 🎓 Learning Objectives

By the end of this lesson, you will be able to:

1. Define a typed `State` schema using Python's `TypedDict`.
2. Write clean node functions that read state safely and return **partial update dicts**.
3. Register nodes and edges on a `StateGraph`, connect `START` and `END`, and compile the runnable graph.
4. Execute a compiled graph with `invoke()` and inspect step-by-step updates with `stream()`.
5. Export and inspect the graph's Mermaid topology using `app.get_graph().draw_mermaid()`.

---

## 📋 Prerequisites

- Python `>= 3.11` with `langgraph>=1.0.0` installed (see [../02-environment-setup/README.md](../02-environment-setup/README.md)).
- Familiarity with `State`, `Node`, and `Edge` concepts from [../01-introduction-to-langgraph/README.md](../01-introduction-to-langgraph/README.md).
- No LLM API key is needed for this lesson.

---

## 🧩 Concepts Covered

- The 4-step LangGraph build rhythm (`State` → `Nodes` → `Edges` → `Compile & Invoke`)
- Immutable-style partial state updates vs in-place mutation
- Defensive dictionary reads inside nodes (`.get(...)`)
- Linear multi-node state evolution (`START` → `create_greeting` → `emphasize` → `END`)
- Graph visualization (`draw_mermaid()` and optional `draw_ascii()`)
- Execution modes: `invoke()` vs `stream(stream_mode="updates" | "values")`

---

## 🗺️ Complete Lesson Navigation

Every file in `04-first-langgraph-program/` is listed below:

| File | Category | Description |
| :--- | :--- | :--- |
| [README.md](./README.md) | Index | Lesson overview, learning objectives, run instructions, and navigation |
| [notes.md](./notes.md) | Study Notes | Comprehensive 19-section walkthrough from schema design to interview prep |
| [code/01_hello_langgraph.py](./code/01_hello_langgraph.py) | Runnable Code | Minimal offline two-node greeting `StateGraph` |
| [references.md](./references.md) | References | Official quickstart, Graph API docs, and v1.0 API reminders |

Cross-module companion guide: [../02-environment-setup/first-langgraph-program.md](../02-environment-setup/first-langgraph-program.md).

---

## 🪜 Recommended Learning Sequence

1. Read [notes.md](./notes.md) carefully to understand every line and design decision behind the greeting graph.
2. Run [code/01_hello_langgraph.py](./code/01_hello_langgraph.py) and verify the output locally.
3. Experiment with `stream()` and `draw_mermaid()` using the snippets in [notes.md](./notes.md).
5. Move on to [../02-environment-setup/first-langgraph-program.md](../02-environment-setup/first-langgraph-program.md) for the multi-turn chatbot preview with LLM integration.

---

## ▶️ Run the Example

From the repository root (inside your virtual environment with `langgraph>=1.0.0`):

```bash
python 00-foundations/04-first-langgraph-program/code/01_hello_langgraph.py
```

---

## 🏋️ Exercises Overview & Expected Outcomes

The exercises in `exercises/` *(omitted in current layout)* progress from small tweaks to multi-branch stateful graphs:

- **Beginner:** Run the starter script with your own name and export the Mermaid topology via `draw_mermaid()`.
- **Intermediate:** Add a `language` field (`"en"`, `"es"`, `"hi"`) to `GreetingState` and implement conditional routing with `path_map`.
- **Advanced:** Add `input_schema`/`output_schema` filtering, an `InMemorySaver` checkpointer, and a unit test suite testing node functions and compiled graph outputs independently.

Completing them prepares you to build real branching, persistent agent graphs in subsequent repository modules.

---

## 📖 Official Documentation Links

- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [LangGraph Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Using the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

# 03 — Understanding the Ecosystem

> Learn how **LangChain**, **LangGraph**, and **LangSmith** work together as three complementary layers—**components**, **stateful orchestration**, and **observability/evaluation**—and run an offline integration workflow demonstrating all three concepts.

---

## 🎯 Overview

New developers often wonder whether LangGraph replaces LangChain, where LangSmith fits in, or whether they need all three on day one. `03-understanding-the-ecosystem` removes that confusion. It explains each pillar's responsibility, provides a decision matrix for picking the **minimum layer** that solves your problem, and includes a zero-API-key runnable script ([code/01_ecosystem_workflow.py](./code/01_ecosystem_workflow.py)) showing LangChain Core messages/runnables running inside a persistent LangGraph `StateGraph` with LangSmith tracing toggle support.

---

## 🎓 Learning Objectives

By the end of this lesson, you will be able to:

1. Explain the distinct roles of **LangChain** (components & integrations), **LangGraph** (stateful cyclic runtime), and **LangSmith** (tracing, datasets, evaluations).
2. Decide which combination of pillars fits a given product requirement without over-engineering.
3. Combine `langchain_core` primitives (`HumanMessage`, `AIMessage`, `RunnableLambda`) with LangGraph v1.0 (`StateGraph`, `MessagesState`, `InMemorySaver`).
4. Enable zero-code-change LangSmith observability using environment variables (`LANGSMITH_TRACING`, `LANGSMITH_PROJECT`).
5. Distinguish current v1.0 APIs (such as `langchain.agents.create_agent`) from deprecated predecessors (`langgraph.prebuilt.create_react_agent`).

---

## 📋 Prerequisites

- Completion of [01-introduction-to-langgraph](../01-introduction-to-langgraph/README.md) (recommended) and familiarity with `StateGraph`, `START`, `END`, and reducers.
- Python `>= 3.11` with `langgraph>=1.0.0` and `langchain-core` installed to run the demo locally (no LLM API keys required).

---

## 🧩 Concepts Covered

- Three-pillar architecture: Components (`LangChain`) + Orchestration (`LangGraph`) + Observability (`LangSmith`)
- `langchain_core` message hierarchy (`HumanMessage`, `AIMessage`, `BaseMessage`) and `RunnableLambda`
- Extending `MessagesState` with custom metadata fields
- Conditional routing with `path_map` and thread-scoped persistence with `InMemorySaver`
- Progressive adoption: starting simple and adding layers only when complexity warrants it
- Tracing, datasets, evaluators, and regression testing concepts in LangSmith

---

## 🗺️ Complete Lesson Navigation

Every file in `03-understanding-the-ecosystem/` is listed below:

| File | Category | Description |
| :--- | :--- | :--- |
| [README.md](./README.md) | Index | Lesson overview, objectives, complete navigation, and run instructions |
| [notes.md](./notes.md) | Study Notes | Comprehensive 19-section study guide synthesizing all three pillars |
| [langchain-overview.md](./langchain-overview.md) | Deep-Dive Guide | Modular packages, models, prompts, tools, LCEL `Runnable`, and `create_agent` |
| [langgraph-overview.md](./langgraph-overview.md) | Deep-Dive Guide | Graph API vs Functional API, short/long-term memory, durability, and deployment |
| [langsmith-overview.md](./langsmith-overview.md) | Deep-Dive Guide | Tracing hierarchy, datasets, evaluators, experiments, and monitoring metrics |
| [ecosystem-comparison.md](./ecosystem-comparison.md) | Deep-Dive Guide | Master side-by-side matrix, scenario guide, ROI heuristic, and trade-offs |
| [code/01_ecosystem_workflow.py](./code/01_ecosystem_workflow.py) | Runnable Code | Offline router combining `langchain_core` messages/Runnables + `MessagesState` + `InMemorySaver` |
| [references.md](./references.md) | References | Official ecosystem docs, observability links, and current vs deprecated API notes |

*(Note: `code/.gitkeep` is preserved to keep the directory tracked across repository layouts.)*

---

## 🪜 Recommended Learning Sequence

1. Read [notes.md](./notes.md) for the consolidated three-pillar mental model and architecture diagram.
2. Read the four preserved deep-dive guides:
   - [langchain-overview.md](./langchain-overview.md) → [langgraph-overview.md](./langgraph-overview.md) → [langsmith-overview.md](./langsmith-overview.md) → [ecosystem-comparison.md](./ecosystem-comparison.md)
3. Inspect and execute [code/01_ecosystem_workflow.py](./code/01_ecosystem_workflow.py).
5. Review [references.md](./references.md) for official LangChain, LangGraph, and LangSmith documentation.

---

## ▶️ Run the Example

From the repository root (with `langgraph>=1.0.0` and `langchain-core` installed):

```bash
python 00-foundations/03-understanding-the-ecosystem/code/01_ecosystem_workflow.py
```

No LLM API key is required. Optionally set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY=...` in your environment to see tracing status toggle to `ENABLED`.

---

## 🏋️ Exercises Overview & Expected Outcomes

The exercises in `exercises/` *(omitted in current layout)* progress across three levels:

- **Beginner:** Classify real engineering requirements into LangChain, LangGraph, or LangSmith and sketch an integrated customer-support diagram in Mermaid.
- **Intermediate:** Extend `code/01_ecosystem_workflow.py` with a retry/clarification branch for ambiguous queries and add a multi-turn thread isolation check (`thread_id` A vs B).
- **Advanced:** Design an evaluation-ready target wrapper, deterministic evaluator function, and three-case golden test suite mirroring the LangSmith `evaluate()` contract—runnable completely offline.

---

## 📖 Official Documentation Links

- [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangSmith Observability Docs](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)

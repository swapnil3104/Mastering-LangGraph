# 🗂️ LangGraph Project Structure

> How to organize LangGraph applications so they scale effortlessly from a **single-file prototype** to a **maintainable, testable, LangGraph-CLI-ready production repository**.

---

## 📑 Table of Contents

1. [🎯 Evolution: Prototype vs Production Layout](#-1-evolution-prototype-vs-production-layout)
2. [📁 Recommended Production Folder Tree](#-2-recommended-production-folder-tree)
3. [🧩 Responsibility of Every Layer](#-3-responsibility-of-every-layer)
4. [🔄 Dependency Flow Architecture (No Circular Imports!)](#-4-dependency-flow-architecture-no-circular-imports)
5. [⚙️ Configuring `langgraph.json` for CLI & Studio](#-5-configuring-langgraphjson-for-cli--studio)
6. [🔐 `.env.example` & `.gitignore` Templates](#-6-envexample--gitignore-templates)
7. [💻 Modular Code Example (State → Nodes → Graph)](#-7-modular-code-example-state--nodes--graph)
8. [📐 Modularity & Coupling Guidelines](#-8-modularity--coupling-guidelines)
9. [🧪 Organizing Unit Tests & Evaluations](#-9-organizing-unit-tests--evaluations)
10. [✅ Advantages & Trade-Offs of Layered Structure](#-10-advantages--trade-offs-of-layered-structure)
11. [⚠️ Common Structural Mistakes & Best Practices](#-11-common-structural-mistakes--best-practices)
12. [🎤 Interview Points](#-12-interview-points)
13. [⚡ Quick Revision](#-13-quick-revision)
14. [📖 Official Documentation & References](#-14-official-documentation--references)

---

## 🎯 1. Evolution: Prototype vs Production Layout

| Stage | Structure | When to Use |
| :--- | :--- | :--- |
| **Stage 1: Single File** | `app.py` (50–150 lines) | Learning, quick experiments, bug repros |
| **Stage 2: Modular Package** | `state.py`, `nodes.py`, `tools.py`, `graph.py` | Small-to-medium apps, MVPs |
| **Stage 3: Multi-Agent / Prod** | `src/my_agent/{state,nodes,edges,tools,prompts,subgraphs,graph}.py` + `tests/` + `langgraph.json` | Team projects, production deployments |

---

## 📁 2. Recommended Production Folder Tree

```text
my-langgraph-app/
├── langgraph.json              # Entrypoint config for `langgraph dev` / deployment
├── pyproject.toml              # Project metadata, dependencies, ruff/pytest config
├── uv.lock                     # Locked deterministic dependency versions
├── .env.example                # Safe template documenting required env vars
├── .env                        # Local secrets (GITIGNORED!)
├── .gitignore
├── README.md
│
├── src/
│   └── my_agent/
│       ├── __init__.py
│       ├── configuration.py    # Runtime config schema (models, limits, flags)
│       ├── state.py            # State TypedDicts, Input/Output schemas, reducers
│       ├── prompts.py          # Prompt templates kept separate from logic
│       ├── tools.py            # @tool definitions & external API wrappers
│       ├── nodes.py            # Pure-ish node functions (or nodes/ package)
│       ├── edges.py            # Conditional routing functions
│       ├── subgraphs/          # Reusable compiled subgraphs (optional)
│       │   └── research.py
│       └── graph.py            # Wires StateGraph and exports compiled `graph`
│
├── tests/
│   ├── unit/                   # Test individual nodes & routers (mocked LLM!)
│   ├── integration/            # Test full graph flows with InMemorySaver
│   └── evals/                  # LangSmith evaluation datasets & scorers
│
└── notebooks/                  # Scratch exploration & Mermaid inspection
    └── playground.ipynb
```

---

## 🧩 3. Responsibility of Every Layer

| File / Folder | Single Responsibility | Should It Import `graph.py`? |
| :--- | :--- | :---: |
| `state.py` | Define `TypedDict` / Pydantic schemas & custom reducers | ❌ Never |
| `prompts.py` | Centralize system prompts & prompt version strings | ❌ Never |
| `tools.py` | Define external tools (APIs, SQL, search, calculators) | ❌ Never |
| `configuration.py` | Typed runtime settings (model name, temperature, thresholds) | ❌ Never |
| `nodes.py` | Read state, invoke models/tools/prompts, return partial deltas | ❌ Never |
| `edges.py` | Conditional routing functions returning node names | ❌ Never |
| `graph.py` | Wire nodes + edges + `compile()` and export `graph` | *(Top layer)* |

---

## 🔄 4. Dependency Flow Architecture (No Circular Imports!)

Enforcing a **strict acyclic import direction** keeps your codebase clean and easy to unit test:

```mermaid
flowchart TB
    ST["state.py"] --> N["nodes.py"]
    PR["prompts.py"] --> N
    TL["tools.py"] --> N
    CF["configuration.py"] --> N
    ST --> ED["edges.py"]
    ST --> GR["graph.py"]
    N --> GR
    ED --> GR
    SUB["subgraphs/"] --> GR
    GR --> EXP["Exported Compiled `graph` (langgraph.json / FastAPI)"]
```

---

## ⚙️ 5. Configuring `langgraph.json` for CLI & Studio

The LangGraph CLI reads `langgraph.json` at your project root to discover dependencies, environment files, and exported compiled graphs:

```json
{
  "dependencies": ["."],
  "graphs": {
    "assistant": "./src/my_agent/graph.py:graph"
  },
  "env": ".env"
}
```

| Field | Meaning |
| :--- | :--- |
| `"dependencies"` | Local package paths (`["."]`) to install in the server environment |
| `"graphs"` | Map of `<graph_id>` → `"<file_path>:<variable_name>"` |
| `"env"` | Path to `.env` file loaded automatically during `langgraph dev` |

> **Important:** When running under `langgraph dev` / LangGraph Server, **do not manually pass a custom `InMemorySaver` inside `graph.py`** if the platform manages persistence automatically—export the un-persisted compiled graph (or separate `build_graph()` factory from the platform export)!

---

## 🔐 6. `.env.example` & `.gitignore` Templates

### `.env.example` (Safe to Commit)

```ini
# LLM Provider Keys (uncomment the provider you use)
OPENAI_API_KEY=your-openai-api-key-here
# ANTHROPIC_API_KEY=your-anthropic-api-key-here
# GOOGLE_API_KEY=your-google-api-key-here

# LangSmith Observability (optional)
LANGSMITH_TRACING=false
LANGSMITH_API_KEY=your-langsmith-api-key-here
LANGSMITH_PROJECT=my-langgraph-app
```

### Key `.gitignore` Entries

```gitignore
# Secrets
.env
.env.local

# Python & virtual environments
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
.mypy_cache/

# Local SQLite / checkpoint DBs
*.db
*.sqlite
*.sqlite3
.langgraph_api/
```

---

## 💻 7. Modular Code Example (State → Nodes → Graph)

### `src/my_agent/state.py`
```python
from typing import TypedDict, Annotated
import operator

class AppState(TypedDict):
    question: str
    draft: str
    steps: Annotated[list[str], operator.add]
```

### `src/my_agent/nodes.py`
```python
from my_agent.state import AppState

def draft_answer(state: AppState) -> dict:
    return {
        "draft": f"Structured answer for: {state['question']}",
        "steps": ["drafted"],
    }
```

### `src/my_agent/graph.py`
```python
from langgraph.graph import StateGraph, START, END
from my_agent.state import AppState
from my_agent.nodes import draft_answer

def build_graph(checkpointer=None):
    builder = StateGraph(AppState)
    builder.add_node("draft", draft_answer)
    builder.add_edge(START, "draft")
    builder.add_edge("draft", END)
    return builder.compile(checkpointer=checkpointer)

# Export for LangGraph CLI / Studio
graph = build_graph()
```

---

## 📐 8. Modularity & Coupling Guidelines

A healthy LangGraph module keeps **node cohesion high** and **import fan-in low**. As a practical heuristic for repository maintainability:

# Average Node Complexity Budget

$$
C_{\text{node}} = \frac{\text{LOC}_{\text{nodes}}}{N_{\text{nodes}}} \le 60
$$

When a single node drifts far beyond ~60–80 lines, extract deterministic helpers (parsing, API formatting, prompt rendering) into dedicated utility modules or split it into two focused nodes.

---

## 🧪 9. Organizing Unit Tests & Evaluations

| Test Layer | What It Tests | Uses Real LLM? | Speed |
| :--- | :--- | :---: | :---: |
| **Unit (`tests/unit/`)** | Pure Python node output deltas & edge routing | ❌ Mocked | ⚡ Milliseconds |
| **Integration (`tests/integration/`)** | Full compiled graph with `InMemorySaver` & fake model | ❌ Fake/Stub | Fast (seconds) |
| **Evaluations (`tests/evals/`)** | Real answer quality, tool accuracy, regression scores | ✅ Real LLM | Slower |

```python
# tests/unit/test_nodes.py
from my_agent.nodes import draft_answer

def test_draft_answer_updates_steps():
    result = draft_answer({"question": "What is a reducer?", "draft": "", "steps": []})
    assert "reducer" in result["draft"]
    assert result["steps"] == ["drafted"]
```

---

## ✅ 10. Advantages & Trade-Offs of Layered Structure

| ✅ Advantages | ⚠️ Trade-Offs |
| :--- | :--- |
| Zero circular imports via strict downward DAG | Slightly more files for tiny toy scripts |
| Fast deterministic unit testing of nodes & routers | Requires discipline to avoid putting business logic inside `graph.py` |
| Drop-in compatibility with `langgraph dev` & Studio | Need consistent editable install (`uv sync`) for `src/` layout |
| Easy to swap prompts or models without touching topology | — |

---

## ⚠️ 11. Common Structural Mistakes & Best Practices

| ❌ Common Mistake | ✅ Best Practice |
| :--- | :--- |
| Putting state, prompts, tools, SQL, and UI in one 1,000-line file | Separate `state.py`, `prompts.py`, `tools.py`, `nodes.py`, `edges.py`, `graph.py` |
| Hardcoding prompts inline inside deeply nested node functions | Keep prompts in `prompts.py` (or LangSmith Prompt Hub) |
| Creating circular imports between `nodes.py` and `graph.py` | Always wire nodes in `graph.py`; nodes never import `graph` |
| Hardcoding `InMemorySaver` when exporting for `langgraph dev` | Expose a `build_graph(checkpointer=None)` factory |

---

## 🎤 12. Interview Points

- **Q1: How do you unit test a LangGraph application without burning LLM tokens?**  
  *Decouple node logic and routing functions from `graph.py`, pass dependencies or fake chat models via config/injection, and test each node's partial state dict directly with `pytest`.*
- **Q2: Why separate `state.py` from `nodes.py`?**  
  *Multiple nodes, routers, and subgraphs share the same schema; isolating `state.py` prevents circular imports and makes the data contract obvious.*
- **Q3: What is the purpose of `langgraph.json`?**  
  *It declares the package dependencies, environment file, and exported `graph` entrypoints consumed by `langgraph dev`, Studio, and LangGraph deployment tooling.*

---

## ⚡ 13. Quick Revision

- **Core layering:** `state.py` / `prompts.py` / `tools.py` → `nodes.py` & `edges.py` → `graph.py`.
- **Import rule:** Strictly downward—never import `graph.py` from inside `nodes.py`.
- **Studio hook:** `langgraph.json` maps graph name to `"./src/my_agent/graph.py:graph"`.
- **Node size rule:** Keep $C_{\text{node}} \le 60$ LOC where practical.

```mermaid
flowchart LR
    S["state.py"] --> N["nodes.py"] --> G["graph.py"] --> D["langgraph dev / API"]
```

---

## 📖 14. Official Documentation & References

| Resource | URL |
| :--- | :--- |
| **Application Structure Guide** | https://docs.langchain.com/oss/python/langgraph/application-structure |
| **LangGraph Local Server (`langgraph.json`)** | https://docs.langchain.com/oss/python/langgraph/local-server |
| **Previous Note** | [installation.md](./installation.md) |
| **Next Recommended Note** | [first-langgraph-program.md](./first-langgraph-program.md) |

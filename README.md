<div align="center">

<!-- Banner Image -->
<img src="./assets/banner.jpg" alt="Mastering LangGraph — Learn | Build | Deploy" width="100%" />

# 🕸️ Mastering LangGraph

### *Learn • Build • Deploy Intelligent Multi-Agent & Stateful AI Workflows*

<p align="center">
  <img src="https://img.shields.io/badge/Status-Complete-00C853?style=for-the-badge&logo=checkmarx&logoColor=white" alt="Complete" />
  <img src="https://img.shields.io/badge/LangGraph-1.0%2B-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white" alt="LangGraph 1.0+" />
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/Modules-18%20Complete-6366F1?style=for-the-badge&logo=bookstack&logoColor=white" alt="18 Modules Complete" />
  <img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="MIT License" />
</p>

<p align="center">
  <a href="https://github.com/swapnil3104/Mastering-LangGraph/stargazers"><img src="https://img.shields.io/github/stars/swapnil3104/Mastering-LangGraph?style=social" alt="GitHub Stars" /></a>
  <a href="https://github.com/swapnil3104/Mastering-LangGraph/network/members"><img src="https://img.shields.io/github/forks/swapnil3104/Mastering-LangGraph?style=social" alt="GitHub Forks" /></a>
  <a href="https://github.com/swapnil3104"><img src="https://img.shields.io/github/followers/swapnil3104?style=social" alt="GitHub Followers" /></a>
</p>

<p align="center">
  <a href="#-about-this-repository">About</a> •
  <a href="#-learning-roadmap">Roadmap</a> •
  <a href="#-curriculum-highlights">Highlights</a> •
  <a href="#-my-ai-learning-ecosystem">Related Repos</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-repository-structure">Structure</a> •
  <a href="#-author--connect">Author</a>
</p>

</div>

---

> [!TIP]
> ### ✅ Complete End-to-End Curriculum (`langgraph >= 1.0.0`)
> All **18 modules** (`00-foundations` through `17-reference-and-cheatsheets`), **140 comprehensive `notes.md` guides**, **473 Markdown documentation files**, and **150 syntax-verified Python scripts** (including offline-friendly examples with deterministic mocks across every lesson and all 10 capstone projects) are populated and ready to study.
> ⭐ **Star & Watch** this repository if it helps your LangGraph journey!

---

## 🎯 About This Repository

**`Mastering-LangGraph`** is a structured, beginner-to-production learning repository dedicated to mastering **LangGraph**—from foundational stateful graphs and Pregel execution internals all the way to **memory, human-in-the-loop (HITL), tool calling, RAG loops, multi-agent architectures, production deployment, testing & observability, and 10 end-to-end capstone projects**.

Every module is designed to be:
- 📖 **Self-Contained** — Structured notes with architecture walkthroughs, API tables, pitfalls, and best practices
- 🗺️ **Visual First** — Accurate Mermaid flowcharts, sequence diagrams, and state-transition blueprints
- 💻 **Hands-On & Offline-Friendly** — Clean, type-hinted Python `3.11+` examples using current `langgraph >= 1.0.0` APIs with deterministic mocks (zero API keys needed to study the logic)
- 🧠 **Interview Ready** — Curated interview Q&As, quizzes, coding challenges, and trade-off comparisons
- 🧭 **Version Aware** — Clearly distinguishes current v1.0 APIs (`langchain.agents.create_agent`, `context_schema`, `input_schema`/`output_schema`, `InMemorySaver`) from deprecated v0.x patterns

---

## 🧭 Core Learning Pillars

| Pillar | What You Will Master |
| :--- | :--- |
| 📖 **Foundations & Fundamentals** | Core mental model, Pregel BSP super-steps, `StateGraph`, nodes, edges, `START`/`END`, compilation |
| 🧩 **State & Control Flow** | `TypedDict`/Pydantic schemas, reducers, `MessagesState`, conditional routing, cycles, subgraphs, `Command`, `Send` |
| 🤖 **LLMs, Tools & AI Agents** | Multi-provider chat models, structured output, `ToolNode`, dynamic tools, `create_agent`, planning & reflection |
| 💾 **Memory & Human-in-the-Loop** | Checkpointers (`InMemorySaver`, SQLite, Postgres), cross-thread `Store`, semantic memory, `interrupt()` & resume |
| 🤝 **Multi-Agent & RAG Systems** | Supervisor, hierarchical teams, handoffs, parallel specialists, Agentic/Adaptive/Corrective/Self-RAG |
| 🚀 **Advanced, Deployment & Ops** | Streaming, durable execution, time travel, `langgraph dev`/`up`, Docker, LangSmith tracing, evals & guardrails |
| 🏗️ **Projects & Interview Prep** | 10 real-world capstone blueprints, graded drills, quizzes, interview Q&A bank, and quick-reference cheatsheets |

---

## 🗺️ Learning Roadmap

```mermaid
flowchart LR
    M0["✅ 00–03\nFoundations & State"] --> M1["✅ 04–05\nWorkflows & LLMs"]
    M1 --> M2["✅ 06–07\nTools & AI Agents"]
    M2 --> M3["✅ 08–09\nMemory & HITL"]
    M3 --> M4["✅ 10–11\nMulti-Agent & RAG"]
    M4 --> M5["✅ 12–14\nAdvanced, Deploy & Ops"]
    M5 --> M6["✅ 15–17\nProjects, Practice & Refs"]
```

### 📊 Complete Module Directory (`00` → `17`)

| # | Module | Status | Notes / Code | Highlights |
| :---: | :--- | :---: | :---: | :--- |
| `00` | **[Foundations](./00-foundations/README.md)** | ✅ Complete | 4 notes • 13 deep-dives • 4 `.py` | Intro, Pregel architecture, Python/`uv` setup, ecosystem, first programs |
| `01` | **[LangGraph Fundamentals](./01-langgraph-fundamentals/README.md)** | ✅ Complete | 5 notes • 8 `.py` | Graph architecture, sync/async nodes, edges, `START`/`END`, compilation |
| `02` | **[State Management](./02-state-management/README.md)** | ✅ Complete | 6 notes • 10 `.py` | `TypedDict`/Pydantic schemas, partial updates, reducers, `MessagesState`, I/O schemas |
| `03` | **[Graph Construction](./03-graph-construction/README.md)** | ✅ Complete | 4 notes • 4 `.py` | `StateGraph` builder, linear & diamond graphs, invocation modes, visualization |
| `04` | **[Workflows & Control Flow](./04-workflows-and-control-flow/README.md)** | ✅ Complete | 10 notes • 10 `.py` | Sequential, conditional, routing, parallel, cycles, subgraphs, `Command`, `Send`, patterns |
| `05` | **[LLM Integration](./05-llm-integration/README.md)** | ✅ Complete | 11 notes • 11 `.py` | Chat models, prompts, structured output, selection, messages, OpenAI/Gemini/Ollama, fallbacks |
| `06` | **[Tools & Tool Calling](./06-tools-and-tool-calling/README.md)** | ✅ Complete | 8 notes • 8 `.py` | `@tool`, custom tools, `ToolNode`, multi-tool & dynamic selection, error handling, APIs |
| `07` | **[Building AI Agents](./07-building-ai-agents/README.md)** | ✅ Complete | 10 notes • 10 `.py` | ReAct (`create_agent`), custom agents, loops, planning, execution, reflection, supervision |
| `08` | **[Memory & Persistence](./08-memory-and-persistence/README.md)** | ✅ Complete | 8 notes • 8 `.py` | Short-term checkpoints, long-term `Store`, threads, storage, semantic memory, history trimming |
| `09` | **[Human-in-the-Loop](./09-human-in-the-loop/README.md)** | ✅ Complete | 7 notes • 7 `.py` | `interrupt()`, approval workflows, tool gating, state edits, safe resume, real-world flows |
| `10` | **[Multi-Agent Systems](./10-multi-agent-systems/README.md)** | ✅ Complete | 10 notes • 10 `.py` | Fundamentals, supervisor, hierarchical teams, networks, handoffs, parallel & orchestration |
| `11` | **[RAG with LangGraph](./11-rag-with-langgraph/README.md)** | ✅ Complete | 11 notes • 11 `.py` | Loaders, chunking, embeddings, vector DBs, Agentic/Adaptive/Corrective/Self-RAG, evals |
| `12` | **[Advanced LangGraph](./12-advanced-langgraph/README.md)** | ✅ Complete | 13 notes • 13 `.py` | Runtime, streaming, dynamic routing, `context_schema`, reducers, retries, durable exec, time travel |
| `13` | **[LangGraph Deployment](./13-langgraph-deployment/README.md)** | ✅ Complete | 8 notes • 8 `.py` | LangGraph Server, Agent Protocol API, assistants, threads/runs, Docker, env config, scaling |
| `14` | **[Testing & Observability](./14-testing-and-observability/README.md)** | ✅ Complete | 9 notes • 9 `.py` | Unit/integration/agent tests, mocking, LangSmith tracing, debugging, evals, security & guardrails |
| `15` | **[Real-World Projects](./15-real-world-projects/README.md)** | ✅ Complete | 10 notes • 10 `.py` | 10 end-to-end capstone blueprints & offline reference implementations |
| `16` | **[Practice & Assessments](./16-practice-and-assessments/README.md)** | ✅ Complete | 6 notes • 6 `.py` | Beginner→advanced drills, coding challenges, CLI quiz runner, interview Q&A bank |
| `17` | **[Reference & Cheatsheets](./17-reference-and-cheatsheets/README.md)** | ✅ Complete | 8 reference guides | API cheatsheet, state reference, common errors, CLI commands, glossary, official links |

### 📘 Supporting Documentation (`docs/`)
[Roadmap](./docs/ROADMAP.md) • [Prerequisites](./docs/PREREQUISITES.md) • [Installation](./docs/INSTALLATION.md) • [Learning Guide](./docs/LEARNING_GUIDE.md) • [Glossary](./docs/GLOSSARY.md) • [Resources](./docs/RESOURCES.md)

---

## 📚 Curriculum Highlights

### 🧱 Foundations Deep-Dive Guides (`00-foundations/`)

In addition to each lesson's `notes.md`, `README.md`, `references.md`, and runnable code, `00-foundations/` preserves **13 dedicated deep-dive guides**:

<details>
<summary><strong>Expand all 13 deep-dive guides in <code>00-foundations/</code></strong></summary>

- **01 — Introduction to LangGraph:** [what-is-langgraph.md](./00-foundations/01-introduction-to-langgraph/what-is-langgraph.md) • [why-langgraph.md](./00-foundations/01-introduction-to-langgraph/why-langgraph.md) • [langgraph-vs-langchain.md](./00-foundations/01-introduction-to-langgraph/langgraph-vs-langchain.md) • [core-concepts.md](./00-foundations/01-introduction-to-langgraph/core-concepts.md) • [architecture-overview.md](./00-foundations/01-introduction-to-langgraph/architecture-overview.md)
- **02 — Environment Setup:** [python-setup.md](./00-foundations/02-environment-setup/python-setup.md) • [installation.md](./00-foundations/02-environment-setup/installation.md) • [project-structure.md](./00-foundations/02-environment-setup/project-structure.md) • [first-langgraph-program.md](./00-foundations/02-environment-setup/first-langgraph-program.md)
- **03 — Understanding the Ecosystem:** [langchain-overview.md](./00-foundations/03-understanding-the-ecosystem/langchain-overview.md) • [langgraph-overview.md](./00-foundations/03-understanding-the-ecosystem/langgraph-overview.md) • [langsmith-overview.md](./00-foundations/03-understanding-the-ecosystem/langsmith-overview.md) • [ecosystem-comparison.md](./00-foundations/03-understanding-the-ecosystem/ecosystem-comparison.md)

</details>

### 🏗️ 10 Real-World Capstone Projects (`15-real-world-projects/`)

| Project | Focus |
| :--- | :--- |
| [01 — AI Research Assistant](./15-real-world-projects/01-ai-research-assistant/README.md) | `Send` fan-out, URL dedupe, `RetryPolicy`, citation grounding loop |
| [02 — Customer Support Agent](./15-real-world-projects/02-customer-support-agent/README.md) | PII redaction, `Command` routing, `context_schema`, `interrupt()` refund gate |
| [03 — Multi-Agent Research System](./15-real-world-projects/03-multi-agent-research-system/README.md) | Supervisor + 4 compiled subgraphs, critic revision loop, handoff logging |
| [04 — Agentic RAG Chatbot](./15-real-world-projects/04-agentic-rag-chatbot/README.md) | Combined CRAG + Self-RAG triage, grading, query rewrite, web fallback |
| [05 — Personal AI Assistant](./15-real-world-projects/05-personal-ai-assistant/README.md) | `InMemoryStore` cross-session memory, `Runtime` scoping, cancel approval gate |
| [06 — Code Review Agent](./15-real-world-projects/06-code-review-agent/README.md) | Parallel Python `ast` analyzers via `Send`, patch-verify loop, security sign-off |
| [07 — Data Analysis Agent](./15-real-world-projects/07-data-analysis-agent/README.md) | Schema profiling, table ACLs, allowlisted query repair, outlier detection |
| [08 — Document Processing Agent](./15-real-world-projects/08-document-processing-agent/README.md) | OCR quality gate, parallel page extraction, reconciliation & HITL edit loop |
| [09 — Travel Planning Agent](./15-real-world-projects/09-travel-planning-agent/README.md) | Preference store, parallel provider search, budget replan loop, booking quote |
| [10 — Autonomous Task Execution Agent](./15-real-world-projects/10-autonomous-task-execution-agent/README.md) | DAG scheduler, circuit breakers, risk gate, fallback replan, archive store |

### 📋 Quick-Reference Guides (`17-reference-and-cheatsheets/`)

[Cheatsheet](./17-reference-and-cheatsheets/langgraph-cheatsheet.md) • [Graph API Reference](./17-reference-and-cheatsheets/graph-api-reference.md) • [State Management Reference](./17-reference-and-cheatsheets/state-management-reference.md) • [Common Errors & Fixes](./17-reference-and-cheatsheets/common-errors.md) • [Useful Commands](./17-reference-and-cheatsheets/useful-commands.md) • [Glossary](./17-reference-and-cheatsheets/glossary.md) • [Official Documentation](./17-reference-and-cheatsheets/official-documentation.md)

---

## 🔗 My AI Learning Ecosystem

Explore companion repositories covering the broader AI engineering stack — **LangChain**, **RAG**, **MCP**, and **LangGraph**:

```mermaid
flowchart LR
    LC["🦜🔗 LangChain Repo\n(Components & Chains)"] --> LG["🕸️ Mastering-LangGraph\n(Stateful Orchestration)"]
    RAG["📚 RAG Repo\n(Retrieval & Knowledge)"] --> LG
    MCP["🔌 MCP Repo\n(Model Context Protocol Tools)"] --> LG
```

| Repository | Topic | Link |
| :--- | :--- | :--- |
| 🦜🔗 **LangChain Repository** | LLMs, prompts, chains, tools, agents & structured outputs | [Explore on GitHub](https://github.com/swapnil3104?tab=repositories) |
| 📚 **RAG Repository** | Retrieval-Augmented Generation, chunking, embeddings & vector search | [Explore on GitHub](https://github.com/swapnil3104?tab=repositories) |
| 🔌 **MCP Repository** | Model Context Protocol servers, clients & agentic tool integrations | [Explore on GitHub](https://github.com/swapnil3104?tab=repositories) |
| 🕸️ **Mastering-LangGraph** | Stateful cyclic graphs, memory, HITL, multi-agent systems *(You are here!)* | [swapnil3104/Mastering-LangGraph](https://github.com/swapnil3104/Mastering-LangGraph) |

---

## ⚡ Quick Start

### 1️⃣ Clone This Repository
```bash
git clone https://github.com/swapnil3104/Mastering-LangGraph.git
cd Mastering-LangGraph
```

### 2️⃣ Set Up Python `3.11+` Environment
```bash
# Recommended: using uv
uv python pin 3.12
uv venv
uv pip install -r requirements.txt

# Alternative: using venv + pip
python -m venv .venv
pip install -U langgraph langchain python-dotenv pydantic grandalf pytest
```

### 3️⃣ Verify Setup & Run Examples
```bash
# Check environment and run smoke graph
python 00-foundations/02-environment-setup/code/01_setup_verification.py

# Run the offline interactive quiz self-check (stdlib only)
python 16-practice-and-assessments/05-quizzes/code/01_quiz_runner.py --self-check

# Run the test suite
pytest
```

### 4️⃣ Minimal Stateful Graph (`langgraph >= 1.0.0`)
```python
from typing import TypedDict
from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    topic: str
    status: str


def learn(state: State) -> dict:
    return {"status": f"Mastering {state['topic']} one graph at a time!"}


builder = StateGraph(State)
builder.add_node("learn", learn)
builder.add_edge(START, "learn")
builder.add_edge("learn", END)

app = builder.compile()
print(app.invoke({"topic": "LangGraph", "status": ""}))
```

For the full setup walkthrough, see [`00-foundations/02-environment-setup/python-setup.md`](./00-foundations/02-environment-setup/python-setup.md).

---

## 📂 Repository Structure

```text
Mastering-LangGraph/
│
├── README.md                       # Repository overview & roadmap (you are here)
├── LICENSE                         # MIT License
├── CONTRIBUTING.md                 # Contribution guidelines & style guide
├── CHANGELOG.md                    # Version history
├── pyproject.toml                  # Package metadata, extras, pytest/ruff/mypy
├── requirements.txt                # Core & optional dependency list
├── .env.example                    # Environment variables template
├── .gitignore                      # Git ignore rules
│
├── docs/                           # Roadmap, setup, glossary, learning guide & resources
│   ├── ROADMAP.md
│   ├── PREREQUISITES.md
│   ├── INSTALLATION.md
│   ├── LEARNING_GUIDE.md
│   ├── GLOSSARY.md
│   └── RESOURCES.md
│
├── 00-foundations/                 # ✅ 26 .md • 4 .py  (includes 13 deep-dive guides)
├── 01-langgraph-fundamentals/      # ✅ 16 .md • 8 .py
├── 02-state-management/            # ✅ 19 .md • 10 .py
├── 03-graph-construction/          # ✅ 13 .md • 4 .py
├── 04-workflows-and-control-flow/  # ✅ 31 .md • 10 .py
├── 05-llm-integration/             # ✅ 34 .md • 11 .py (incl. OpenAI, Gemini & Ollama)
├── 06-tools-and-tool-calling/      # ✅ 25 .md • 8 .py
├── 07-building-ai-agents/          # ✅ 31 .md • 10 .py
├── 08-memory-and-persistence/      # ✅ 25 .md • 8 .py
├── 09-human-in-the-loop/           # ✅ 22 .md • 7 .py
├── 10-multi-agent-systems/         # ✅ 31 .md • 10 .py
├── 11-rag-with-langgraph/          # ✅ 34 .md • 11 .py
├── 12-advanced-langgraph/          # ✅ 40 .md • 13 .py
├── 13-langgraph-deployment/        # ✅ 25 .md • 8 .py
├── 14-testing-and-observability/   # ✅ 28 .md • 9 .py
├── 15-real-world-projects/         # ✅ 31 .md • 10 .py (10 capstone projects)
├── 16-practice-and-assessments/    # ✅ 19 .md • 6 .py  (drills, quizzes & interview bank)
├── 17-reference-and-cheatsheets/   # ✅ 8 .md  (API, state, errors, CLI & glossary)
│
├── assets/                         # Banner, architecture, diagrams, flowcharts & screenshots
│   ├── banner.jpg
│   ├── architecture/
│   ├── diagrams/
│   ├── flowcharts/
│   ├── illustrations/
│   └── screenshots/
│
└── tests/                          # Shared fixtures, unit, integration & agent test folders
    ├── conftest.py
    ├── agents/
    ├── unit/
    │   └── test_foundations_smoke.py
    └── integration/
        └── test_checkpointing_smoke.py
```

---

## 📖 Official Documentation References

| Resource | Link |
| :--- | :--- |
| **LangGraph Python Overview** | https://docs.langchain.com/oss/python/langgraph/overview |
| **LangGraph Quickstart** | https://docs.langchain.com/oss/python/langgraph/quickstart |
| **Use the Graph API** | https://docs.langchain.com/oss/python/langgraph/use-graph-api |
| **Persistence & Memory** | https://docs.langchain.com/oss/python/langgraph/persistence |
| **Human-in-the-Loop / Interrupts** | https://docs.langchain.com/oss/python/langgraph/interrupts |
| **LangChain Agents (`create_agent`)** | https://docs.langchain.com/oss/python/langchain/agents |
| **LangSmith Observability** | https://docs.langchain.com/oss/python/langsmith/observability |
| **LangChain Academy** | https://academy.langchain.com/ |
| **LangGraph GitHub Repository** | https://github.com/langchain-ai/langgraph |
| **LangGraph Python API Reference** | https://reference.langchain.com/python/langgraph/ |

> **Verification Note:** All `150` Python scripts across this repository pass `python -m py_compile` syntax validation. Expected outputs shown inside `notes.md` for LangGraph-dependent examples are labeled as illustrative unless executed with `langgraph >= 1.0.0` installed locally.

---

## 🤝 Contributing

Feedback, typo fixes, diagrams, additional live-provider examples, and new test cases are always welcome!
1. **Star** ⭐ the repo if it helps your learning journey.
2. **Open an Issue** for topic requests, bugs, or API updates.
3. **Submit a Pull Request** following [CONTRIBUTING.md](./CONTRIBUTING.md).

---

## 👨‍💻 Author & Connect

<div align="center">

**Swapnil Sanjay Patil** (`@swapnil3104`)  
*AI / ML • Generative AI • Agentic Systems • Full-Stack Development*

[![GitHub](https://img.shields.io/badge/GitHub-swapnil3104-181717?style=for-the-badge&logo=github)](https://github.com/swapnil3104)

---

### ⭐ *If this repository helps you master LangGraph, consider giving it a star!*

</div>

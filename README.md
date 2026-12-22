<div align="center">

<!-- Banner Image -->
<img src="./assets/banner.jpg" alt="Mastering LangGraph — Learn | Build | Deploy" width="100%" />

# 🕸️ Mastering LangGraph

### *Learn • Build • Deploy Intelligent Multi-Agent & Stateful AI Workflows*

<p align="center">
  <img src="https://img.shields.io/badge/Status-Under%20Development-FF6B35?style=for-the-badge&logo=rocket&logoColor=white" alt="Under Development" />
  <img src="https://img.shields.io/badge/Updates-Daily-00D4AA?style=for-the-badge&logo=clockify&logoColor=white" alt="Updated Daily" />
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/LangGraph-Stateful%20Agents-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white" alt="LangGraph" />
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
  <a href="#-what-is-live-right-now">Live Modules</a> •
  <a href="#-my-ai-learning-ecosystem">Related Repos</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-author--connect">Author</a>
</p>

</div>

---

> [!IMPORTANT]
> ### 🚧 Under Active Development — Updated Daily!
> This repository is **actively under development** and is **updated daily** with fresh deep-dive Markdown notes, Mermaid architecture diagrams, runnable Python examples, interview prep, and real-world agent projects.
> ⭐ **Star & Watch** this repository to follow along with daily updates as new modules go live!

---

## 🎯 About This Repository

**`Mastering-LangGraph`** is a structured, beginner-to-production learning repository dedicated to mastering **LangGraph**—from foundational stateful graphs and Pregel execution internals all the way to **memory, human-in-the-loop (HITL), MCP tool integrations, multi-agent architectures, deployment strategies, and real-world projects**.

Every topic is crafted to be:
- 📖 **Crystal Clear** — Structured notes with Table of Contents, tables, and visual intuition
- 🗺️ **Visual First** — Mermaid flowcharts, sequence diagrams, and architecture blueprints
- 💻 **Hands-On** — Clean, modern Python `3.11+` examples using current LangGraph APIs
- 🧠 **Interview Ready** — Best practices, common pitfalls, math intuition, and key Q&As
- 🔄 **Continuously Updated** — New chapters, code demos, and projects added every day

---

## 🧭 Core Learning Pillars

| Pillar | What You Will Master |
| :--- | :--- |
| 📖 **LangGraph Basics** | Core concepts, why cyclic graphs beat naive chains, LangGraph vs LangChain, ecosystem |
| 🧩 **Graph Workflows & State Management** | `StateGraph`, `TypedDict`, reducers, conditional edges, `Command`, `Send`, subgraphs |
| 🤝 **Multi-Agent Systems** | Supervisor, router, handoffs, swarm, and collaborative agent teams |
| 💾 **Memory & Persistence** | Checkpointers (`InMemorySaver`, SQLite, PostgreSQL), long-term `Store`, time travel |
| 🛠️ **Tools & Integrations** | Tool calling, RAG loops, MCP (Model Context Protocol), external APIs |
| 🚀 **Deployment Strategies** | `langgraph dev`, LangGraph Studio, FastAPI, Docker, streaming, LangSmith monitoring |
| 📋 **Real-World Projects** | End-to-end production-style agentic systems built step by step |

---

## 🗺️ Learning Roadmap

```mermaid
flowchart LR
    M0["✅ 00-foundations<br/>(Live Now!)"] --> M1["🚧 Graph Workflows<br/>& State"]
    M1 --> M2["⏳ Tools, RAG &<br/>MCP Integration"]
    M2 --> M3["⏳ Persistence, Memory<br/>& HITL"]
    M3 --> M4["⏳ Multi-Agent<br/>Architectures"]
    M4 --> M5["⏳ Evaluation &<br/>Deployment"]
    M5 --> M6["⏳ Real-World<br/>Capstone Projects"]
```

### 📊 Module Progress Tracker

| # | Module | Status | Progress | Highlights |
| :---: | :--- | :---: | :---: | :--- |
| `00` | **[Foundations](./00-foundations/README.md)** | ✅ **Completed** | `14 / 14` notes | Intro, Pregel architecture, Python/`uv` setup, first programs, ecosystem |
| `01` | Graph Workflows & State Management | 🚧 *Coming Next* | `Planned` | Reducers, branching, loops, `Command`, `Send`, subgraphs |
| `02` | Tools, RAG & MCP Integrations | ⏳ *Planned* | `Planned` | `ToolNode`, Agentic/Corrective RAG, MCP adapters |
| `03` | Memory, Persistence & HITL | ⏳ *Planned* | `Planned` | SQLite/Postgres checkpointers, `Store`, `interrupt()`, time travel |
| `04` | Multi-Agent Systems | ⏳ *Planned* | `Planned` | Supervisor, hierarchical teams, handoffs, dynamic map-reduce |
| `05` | Observability, Evals & Deployment | ⏳ *Planned* | `Planned` | LangSmith tracing/evals, streaming UX, `langgraph dev`, production ops |
| `06` | Real-World Projects | ⏳ *Planned* | `Planned` | End-to-end portfolio-grade agentic applications |

---

## 📚 What Is Live Right Now

All **14 comprehensive guides** inside [`00-foundations/`](./00-foundations/README.md) are live and ready to study:

<details open>
<summary><strong>🧱 <code>00-foundations/</code> — 14 Complete Markdown Guides</strong></summary>

#### 0️⃣ Module Index
- [00-foundations/README.md](./00-foundations/README.md) — Roadmap, glossary, execution formulas & capstone blueprint

#### 1️⃣ `01-introduction-to-langgraph/`
| Note | Focus |
| :--- | :--- |
| [what-is-langgraph.md](./00-foundations/01-introduction-to-langgraph/what-is-langgraph.md) | Mental model, core building blocks, self-correcting mini-project |
| [why-langgraph.md](./00-foundations/01-introduction-to-langgraph/why-langgraph.md) | Chain failure modes, reliability math, retry/fallback graph |
| [langgraph-vs-langchain.md](./00-foundations/01-introduction-to-langgraph/langgraph-vs-langchain.md) | Side-by-side comparison, decision formula, migration map |
| [core-concepts.md](./00-foundations/01-introduction-to-langgraph/core-concepts.md) | State, Reducers, Nodes, Edges, `Command`, `Send`, Checkpointers, Streaming |
| [architecture-overview.md](./00-foundations/01-introduction-to-langgraph/architecture-overview.md) | Pregel BSP super-steps, channels, checkpoints & time travel |

#### 2️⃣ `02-environment-setup/`
| Note | Focus |
| :--- | :--- |
| [python-setup.md](./00-foundations/02-environment-setup/python-setup.md) | Python `>= 3.11`, `uv` vs `venv`, IDE setup, secret hygiene |
| [installation.md](./00-foundations/02-environment-setup/installation.md) | Core install, provider integrations, checkpointers & LangGraph CLI |
| [project-structure.md](./00-foundations/02-environment-setup/project-structure.md) | Production folder layout, `langgraph.json`, testing strategy |
| [first-langgraph-program.md](./00-foundations/02-environment-setup/first-langgraph-program.md) | Zero-API-key graph, memory chatbot, streaming & tool-calling loop |

#### 3️⃣ `03-understanding-the-ecosystem/`
| Note | Focus |
| :--- | :--- |
| [langchain-overview.md](./00-foundations/03-understanding-the-ecosystem/langchain-overview.md) | Packages, `Runnable`/LCEL, models, tools & structured outputs |
| [langgraph-overview.md](./00-foundations/03-understanding-the-ecosystem/langgraph-overview.md) | Graph API vs Functional API, memory layers & deployment options |
| [langsmith-overview.md](./00-foundations/03-understanding-the-ecosystem/langsmith-overview.md) | Tracing, datasets, evaluators, cost/latency monitoring |
| [ecosystem-comparison.md](./00-foundations/03-understanding-the-ecosystem/ecosystem-comparison.md) | Master decision matrix & unified 3-pillar code demo |

</details>

---

## 🔗 My AI Learning Ecosystem

Explore my companion repositories covering the full modern AI engineering stack — **LangChain**, **RAG**, **MCP**, and now **LangGraph**:

```mermaid
flowchart LR
    LC["🦜🔗 LangChain Repo<br/>(Components & Chains)"] --> LG["🕸️ Mastering-LangGraph<br/>(Stateful Orchestration)"]
    RAG["📚 RAG Repo<br/>(Retrieval & Knowledge)"] --> LG
    MCP["🔌 MCP Repo<br/>(Model Context Protocol Tools)"] --> LG
```

| Repository | Topic | Link |
| :--- | :--- | :--- |
| 🦜🔗 **LangChain Repository** | LLMs, prompts, chains, tools, agents & structured outputs | [Explore on GitHub](https://github.com/swapnil3104?tab=repositories) *(replace with exact repo link)* |
| 📚 **RAG Repository** | Retrieval-Augmented Generation, chunking, embeddings & vector search | [Explore on GitHub](https://github.com/swapnil3104?tab=repositories) *(replace with exact repo link)* |
| 🔌 **MCP Repository** | Model Context Protocol servers, clients & agentic tool integrations | [Explore on GitHub](https://github.com/swapnil3104?tab=repositories) *(replace with exact repo link)* |
| 🕸️ **Mastering-LangGraph** | Stateful cyclic graphs, memory, HITL, multi-agent systems *(You are here!)* | [swapnil3104/Mastering-LangGraph](https://github.com/swapnil3104/Mastering-LangGraph) |

> 💡 **Update Note:** Share or paste the exact URLs for your **LangChain**, **RAG**, and **MCP** repos into the table above so learners can jump directly to each repo in one click.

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
uv pip install langgraph langchain python-dotenv grandalf

# Alternative: using venv + pip
python -m venv .venv
pip install -U langgraph langchain python-dotenv grandalf
```

### 3️⃣ Run Your First Stateful Graph
```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    topic: str
    status: str

def learn(state: State) -> dict:
    return {"status": f"Mastering {state['topic']} one graph at a time! 🚀"}

builder = StateGraph(State)
builder.add_node("learn", learn)
builder.add_edge(START, "learn")
builder.add_edge("learn", END)

app = builder.compile()
print(app.invoke({"topic": "LangGraph", "status": ""}))
```

For the full setup walkthrough, check out [`00-foundations/02-environment-setup/`](./00-foundations/02-environment-setup/python-setup.md).

---

## 📂 Repository Structure

```text
Mastering-LangGraph/
├── assets/
│   └── banner.jpg                  # Repository hero banner
├── 00-foundations/                 # ✅ Complete (14 Markdown guides)
│   ├── README.md
│   ├── 01-introduction-to-langgraph/
│   ├── 02-environment-setup/
│   └── 03-understanding-the-ecosystem/
└── README.md                       # You are here!
```

> *More folders (`01-graph-workflows/`, `02-tools-and-rag/`, `03-memory-and-hitl/`, `04-multi-agent/`, `05-deployment/`, `projects/`, `docs/`) will be added progressively with daily updates!*

---

## 📖 Official Documentation References

| Resource | Link |
| :--- | :--- |
| **LangChain / LangGraph Docs** | https://docs.langchain.com |
| **LangGraph Python Overview** | https://docs.langchain.com/oss/python/langgraph/overview |
| **LangSmith Observability Docs** | https://docs.langchain.com/langsmith/home |
| **API Reference** | https://reference.langchain.com |
| **LangGraph GitHub** | https://github.com/langchain-ai/langgraph |

---

## 🤝 Contributing & Daily Updates

Since this repo is **actively updated daily**, feedback, typo fixes, diagrams, and topic suggestions are always welcome!
1. **Star** ⭐ the repo if it helps your learning journey.
2. **Open an Issue** for topic requests or corrections.
3. **Submit a Pull Request** to improve notes, examples, or add mini-projects.

---

## 👨‍💻 Author & Connect

<div align="center">

**Swapnil Sanjay Patil** (`@swapnil3104`)  
*AI / ML • Generative AI • Agentic Systems • Full-Stack Development*

[![GitHub](https://img.shields.io/badge/GitHub-swapnil3104-181717?style=for-the-badge&logo=github)](https://github.com/swapnil3104)

---

### ⭐ *If this repository helps you master LangGraph, consider giving it a star!*
*Last Updated: Daily — Follow along for the next module!*

</div>

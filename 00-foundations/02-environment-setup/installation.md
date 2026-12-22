# 📦 Installing LangGraph & Dependencies

> A complete, modular installation guide covering **minimal core installs**, **LLM provider integrations**, **persistence checkpointers (SQLite & PostgreSQL)**, **LangSmith**, **LangGraph CLI / Studio**, and **installation verification**.

---

## 📑 Table of Contents

1. [🎯 Modular Package Architecture](#-1-modular-package-architecture)
2. [⚡ Core Installation (Minimal Start)](#-2-core-installation-minimal-start)
3. [🤖 Installing LLM Provider Integrations](#-3-installing-llm-provider-integrations)
4. [💾 Installing Checkpointers & Memory Stores](#-4-installing-checkpointers--memory-stores)
5. [🛠️ Installing LangGraph CLI & Local Dev Server](#-5-installing-langgraph-cli--local-dev-server)
6. [📊 Installing Optional Visualization & Utility Extras](#-6-installing-optional-visualization--utility-extras)
7. [📋 Complete Package Matrix](#-7-complete-package-matrix)
8. [📐 Minimal Footprint & Dependency Graph](#-8-minimal-footprint--dependency-graph)
9. [💻 Verification Script: Confirm Every Installed Component](#-9-verification-script-confirm-every-installed-component)
10. [🔄 Upgrading Safely & Checking Versions](#-10-upgrading-safely--checking-versions)
11. [⚠️ Common Installation Mistakes & Troubleshooting](#-11-common-installation-mistakes--troubleshooting)
12. [⚡ Quick Revision](#-12-quick-revision)
13. [📖 Official Documentation & References](#-13-official-documentation--references)

---

## 🎯 1. Modular Package Architecture

LangGraph follows a **modular "install only what you need" philosophy**. You do not have to install every vector DB or LLM SDK on day one.

```mermaid
flowchart TB
    CORE["langgraph (Core Graph + Pregel Runtime)"]
    CORE --> LC["langchain + langchain-core (Optional Helpers)"]
    LC --> P1["langchain-openai"]
    LC --> P2["langchain-anthropic"]
    LC --> P3["langchain-google-genai"]
    LC --> P4["langchain-ollama"]
    CORE --> CP1["langgraph-checkpoint-sqlite (Local DB)"]
    CORE --> CP2["langgraph-checkpoint-postgres (Prod DB)"]
    CORE --> CLI["langgraph-cli[inmem] (Dev Server & Studio)"]
    CORE --> LS["langsmith (Tracing & Evals)"]
```

---

## ⚡ 2. Core Installation (Minimal Start)

Start with just `langgraph` and `python-dotenv`:

```bash
# With uv (recommended)
uv add langgraph python-dotenv

# With pip
pip install -U langgraph python-dotenv
```

If you also want LangChain's model initialization (`init_chat_model`), `@tool` decorator, and message utilities:

```bash
# With uv
uv add langgraph langchain python-dotenv

# With pip
pip install -U langgraph langchain python-dotenv
```

---

## 🤖 3. Installing LLM Provider Integrations

Pick **one** provider to begin (you can add others anytime):

| Provider | Package | Env Variable | Install Command (`uv`) |
| :--- | :--- | :--- | :--- |
| **OpenAI** | `langchain-openai` | `OPENAI_API_KEY` | `uv add langchain-openai` |
| **Anthropic (Claude)** | `langchain-anthropic` | `ANTHROPIC_API_KEY` | `uv add langchain-anthropic` |
| **Google Gemini** | `langchain-google-genai` | `GOOGLE_API_KEY` | `uv add langchain-google-genai` |
| **Ollama (Local Free Models)** | `langchain-ollama` | *(None — local server)* | `uv add langchain-ollama` |
| **Groq** | `langchain-groq` | `GROQ_API_KEY` | `uv add langchain-groq` |
| **AWS Bedrock** | `langchain-aws` | AWS credentials | `uv add langchain-aws` |

> **Zero-cost local option:** Install [Ollama](https://ollama.com), pull a model like `ollama pull llama3.2`, and install `langchain-ollama`—zero API spend while learning!

---

## 💾 4. Installing Checkpointers & Memory Stores

`InMemorySaver` ships inside `langgraph` for free (no extra install). For persistent databases across process restarts:

| Backend | Package | Use Case | Install Command |
| :--- | :--- | :--- | :--- |
| **In-Memory** | *(Built-in)* | Unit tests, quick demos | Already in `langgraph` |
| **SQLite** | `langgraph-checkpoint-sqlite` | Local apps, CLI tools, prototypes | `uv add langgraph-checkpoint-sqlite` |
| **PostgreSQL** | `langgraph-checkpoint-postgres` | Multi-user production deployments | `uv add langgraph-checkpoint-postgres "psycopg[binary,pool]"` |

---

## 🛠️ 5. Installing LangGraph CLI & Local Dev Server

The **LangGraph CLI** lets you run your graphs locally with hot-reload, inspect threads, debug time-travel checkpoints, and connect visually to **LangGraph Studio**:

```bash
# With uv
uv add --dev "langgraph-cli[inmem]"

# With pip
pip install -U "langgraph-cli[inmem]"

# Start local dev server (requires langgraph.json)
langgraph dev
```

---

## 📊 6. Installing Optional Visualization & Utility Extras

| Purpose | Package | Notes |
| :--- | :--- | :--- |
| **ASCII Graph Diagrams** | `grandalf` | Required for `app.get_graph().draw_ascii()` |
| **Environment Variables** | `python-dotenv` | Loads `.env` cleanly |
| **Structured Validation** | `pydantic` | Installed with core deps; useful for strict schemas |
| **LangSmith Tracing** | `langsmith` | Included with `langchain-core`, pin explicitly if needed |
| **Async HTTP Clients** | `httpx` | Clean async tool/API calls inside nodes |

```bash
uv add grandalf httpx
```

---

## 📋 7. Complete Package Matrix

### Recommended Starter `requirements.txt`

```text
# Core Orchestration
langgraph>=1.0.0
langchain>=1.0.0

# Pick your LLM provider(s)
langchain-openai
# langchain-anthropic
# langchain-google-genai
# langchain-ollama

# Utilities & Observability
python-dotenv
langsmith
grandalf

# Optional Persistence
# langgraph-checkpoint-sqlite
# langgraph-checkpoint-postgres
# psycopg[binary,pool]
```

### Recommended Dev Dependencies

```bash
uv add --dev pytest pytest-asyncio ruff ipykernel "langgraph-cli[inmem]"
```

---

## 📐 8. Minimal Footprint & Dependency Graph

A useful production principle is minimizing unnecessary transitive dependencies:

# Attack / Failure Surface Ratio

$$
R_{\text{surface}} = \frac{N_{\text{installed}}}{N_{\text{used}}}
$$

Keeping $R_{\text{surface}}$ close to $1.0$ yields:
- Faster Docker builds & CI pipelines.
- Fewer CVEs and version conflicts.
- Simpler major-version upgrades.

---

## 💻 9. Verification Script: Confirm Every Installed Component

Run this script to verify core imports, versions, and optional extras:

```python
import importlib.metadata

PACKAGES = [
    "langgraph",
    "langchain",
    "langchain-core",
    "langsmith",
    "python-dotenv",
    "grandalf",
    "langchain-openai",
    "langchain-anthropic",
    "langchain-google-genai",
    "langchain-ollama",
    "langgraph-checkpoint-sqlite",
    "langgraph-checkpoint-postgres",
]

print(f"{'Package':<32} {'Status':<12} {'Version'}")
print("-" * 60)
for pkg in PACKAGES:
    try:
        ver = importlib.metadata.version(pkg)
        print(f"{pkg:<32} {'INSTALLED':<12} {ver}")
    except importlib.metadata.PackageNotFoundError:
        print(f"{pkg:<32} {'optional':<12} -")

# Smoke-test core StateGraph import
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
print("\n✅ Core LangGraph imports verified successfully!")
```

---

## 🔄 10. Upgrading Safely & Checking Versions

```bash
# Inspect outdated packages
uv pip list --outdated

# Upgrade LangGraph stack deliberately
uv lock --upgrade-package langgraph --upgrade-package langchain-core
uv sync

# Verify single package version
python -c "import langgraph, importlib.metadata as m; print(m.version('langgraph'))"
```

> **Always run your test suite** after upgrading minor/major versions before deploying to production!

---

## ⚠️ 11. Common Installation Mistakes & Troubleshooting

| ❌ Error / Symptom | 🔍 Root Cause | ✅ Solution |
| :--- | :--- | :--- |
| `ModuleNotFoundError: No module named 'langgraph'` | Installed in wrong Python / forgotten `.venv` | Check `which python` / activate `.venv` |
| `ImportError: cannot import name 'InMemorySaver'` | Very old `langgraph` version | Upgrade: `pip install -U langgraph` |
| `ImportError: Install grandalf...` | Calling `draw_ascii()` without `grandalf` | Install `uv add grandalf` (or use `draw_mermaid()`) |
| `psycopg` build fails on Windows/Linux | Missing C libpq headers | Install binary wheel: `pip install "psycopg[binary,pool]"` |
| `langgraph: command not found` | Installed CLI without `.venv` active or missing package | `uv add --dev "langgraph-cli[inmem]"` and run `uv run langgraph dev` |

---

## ⚡ 12. Quick Revision

- **Fastest start:** `uv add langgraph python-dotenv`
- **Full beginner starter:** `uv add langgraph langchain langchain-openai python-dotenv grandalf`
- **Local persistence:** `uv add langgraph-checkpoint-sqlite`
- **Prod persistence:** `uv add langgraph-checkpoint-postgres "psycopg[binary,pool]"`
- **Visual local dev:** `uv add --dev "langgraph-cli[inmem]"` → `langgraph dev`

---

## 📖 13. Official Documentation & References

| Resource | URL |
| :--- | :--- |
| **LangGraph Quickstart & Install** | https://docs.langchain.com/oss/python/langgraph/quickstart |
| **Local Server & CLI (`langgraph dev`)** | https://docs.langchain.com/oss/python/langgraph/local-server |
| **LangGraph PyPI** | https://pypi.org/project/langgraph/ |
| **Previous Note** | [python-setup.md](./python-setup.md) |
| **Next Recommended Note** | [project-structure.md](./project-structure.md) |

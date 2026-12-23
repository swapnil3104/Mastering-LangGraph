# 📦 Installation Guide

> Quick, cross-platform installation instructions for **Windows (PowerShell)**, **macOS**, and **Linux** using `uv` (recommended) or standard `venv` + `pip`.

---

## 📑 Table of Contents

1. [✅ System Requirements](#-1-system-requirements)
2. [⚡ Option A: Install with `uv` (Recommended)](#-2-option-a-install-with-uv-recommended)
3. [🐍 Option B: Install with `venv` + `pip`](#-3-option-b-install-with-venv--pip)
4. [🔌 Optional Extras Matrix](#-4-optional-extras-matrix)
5. [🔐 Environment Variables Setup](#-5-environment-variables-setup)
6. [🧪 Verify Installation & Run Smoke Tests](#-6-verify-installation--run-smoke-tests)
7. [🩺 Troubleshooting](#-7-troubleshooting)

---

## ✅ 1. System Requirements

- **Python:** `>= 3.11` (`3.12` recommended)
- **Git:** Any modern version
- **OS:** Windows 10/11, macOS 13+, or Linux (Ubuntu 22.04+)

---

## ⚡ 2. Option A: Install with `uv` (Recommended)

```bash
# Clone the repository
git clone https://github.com/swapnil3104/Mastering-LangGraph.git
cd Mastering-LangGraph

# Pin Python 3.12 and create .venv
uv python install 3.12
uv python pin 3.12
uv venv

# Install core + dev tools
uv pip install -r requirements.txt
# Or install pyproject extras:
# uv pip install -e ".[dev,providers]"
```

---

## 🐍 3. Option B: Install with `venv` + `pip`

### Windows (PowerShell)
```powershell
git clone https://github.com/swapnil3104/Mastering-LangGraph.git
cd Mastering-LangGraph
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### macOS / Linux
```bash
git clone https://github.com/swapnil3104/Mastering-LangGraph.git
cd Mastering-LangGraph
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## 🔌 4. Optional Extras Matrix

| Extra | Command (`uv pip install -e ".[<extra>]"`) | Unlocks |
| :--- | :--- | :--- |
| **`openai`** | `.[openai]` | OpenAI models & embeddings |
| **`anthropic`** | `.[anthropic]` | Claude models |
| **`google`** | `.[google]` | Google Gemini models |
| **`ollama`** | `.[ollama]` | Free local Ollama models |
| **`sqlite`** | `.[sqlite]` | Local SQLite checkpointer (`08`) |
| **`postgres`** | `.[postgres]` | Production Postgres checkpointer (`08`, `13`) |
| **`rag`** | `.[rag]` | Text splitters & Chroma vector DB (`11`) |
| **`mcp`** | `.[mcp]` | MCP server/client adapters (`06`) |
| **`server`** | `.[server]` | `langgraph dev` CLI & Studio (`13`) |
| **`observability`** | `.[observability]` | LangSmith tracing & evals (`14`) |
| **`dev`** | `.[dev]` | `pytest`, `ruff`, `mypy`, `ipykernel` |

---

## 🔐 5. Environment Variables Setup

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

```bash
# macOS / Linux
cp .env.example .env
```

Edit `.env` and add **at least one** LLM provider key (or use local Ollama with zero API cost). Never commit `.env`.

---

## 🧪 6. Verify Installation & Run Smoke Tests

```bash
python -c "import langgraph, langchain; print('LangGraph & LangChain ready!')"
pytest
```

---

## 🩺 7. Troubleshooting

| Issue | Fix |
| :--- | :--- |
| `Activate.ps1 cannot be loaded` (Windows) | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `ModuleNotFoundError: langgraph` | Ensure `.venv` is activated before running `python` |
| `psycopg` build error | Install binary extra: `pip install "psycopg[binary,pool]"` |
| ASCII diagram missing `grandalf` | `pip install grandalf` (or use `draw_mermaid()`) |

For deeper walkthroughs, see [00-foundations/02-environment-setup/installation.md](../00-foundations/02-environment-setup/installation.md).

# Useful Commands

Day-to-day CLI commands for environment management, running examples, testing, linting, type-checking, local LangGraph Server development, and syntax verification.

---

## 1. Python Environment & Dependency Installation

```bash
# Option A: uv (recommended — fast, reproducible)
uv python pin 3.12
uv venv
uv pip install -r requirements.txt

# Option B: standard venv + pip
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -U langgraph langchain python-dotenv pydantic grandalf httpx pytest ruff
```

Install optional extras from `pyproject.toml`:

```bash
pip install -e ".[openai,sqlite,observability,dev]"
# or with uv:
uv pip install -e ".[providers,rag,mcp,server,dev]"
```

---

## 2. Running Verification & Examples

```bash
# Verify environment and run offline smoke graph
python 00-foundations/02-environment-setup/code/01_setup_verification.py

# Run any lesson script directly
python 00-foundations/04-first-langgraph-program/code/01_hello_langgraph.py

# Syntax-check all Python files without executing them
python -m compileall -q .
```

---

## 3. Testing, Linting & Type Checking

```bash
# Run full test suite (configured in pyproject.toml)
pytest

# Run unit tests only (offline, fast)
pytest tests/unit

# Run integration tests (checkpointing smoke tests)
pytest tests/integration

# Lint & check formatting with Ruff
ruff check .
ruff format --check .

# Auto-fix lint issues and format
ruff check --fix .
ruff format .

# Type-check with MyPy
mypy 00-foundations 01-langgraph-fundamentals 02-state-management 03-graph-construction
```

---

## 4. LangGraph CLI & Local Dev Server

```bash
# Install CLI with in-memory runtime
pip install "langgraph-cli[inmem]"

# Scaffold a project config (langgraph.json)
langgraph new my-agent

# Start local dev server + LangGraph Studio
langgraph dev

# Build production Docker image from langgraph.json
langgraph build -t my-langgraph-agent:latest

# Validate langgraph.json and launch with Docker Compose
langgraph up
```

---

## 5. Inspecting Installed Package Versions

```bash
python -c "import langgraph, langchain, pydantic; print('ok')"
pip show langgraph langchain langchain-core langgraph-checkpoint-sqlite langsmith
```

---

## 6. Key Environment Variables (`.env`)

Copy `.env.example` to `.env` (never commit `.env`):

```env
# LLM Providers (configure only what you use)
OPENAI_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here
GOOGLE_API_KEY=your_key_here
GROQ_API_KEY=your_key_here

# LangSmith Observability
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your_key_here
LANGSMITH_PROJECT=mastering-langgraph

# Optional Persistence
DATABASE_URL=postgresql://user:pass@localhost:5432/langgraph
```

---

## 7. Git Safety Checks

```bash
git status
git diff --stat
# Ensure secrets are never staged
git grep -n "sk-" || true
```

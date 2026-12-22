# 🐍 Python Setup for LangGraph

> Set up a fast, clean, reproducible **Python 3.11+ development environment** tailored for LangGraph, type safety, async execution, and modern dependency management using `uv` (or `venv`/`pip`).

---

## 📑 Table of Contents

1. [🎯 Python Version Requirements & Compatibility](#-1-python-version-requirements--compatibility)
2. [⚖️ Choosing a Package & Environment Manager](#-2-choosing-a-package--environment-manager)
3. [🚀 Step-by-Step Setup with `uv` (Recommended)](#-3-step-by-step-setup-with-uv-recommended)
4. [🛠️ Alternative Setup with Standard `venv` + `pip`](#-4-alternative-setup-with-standard-venv--pip)
5. [💻 IDE & Tooling Configuration (VS Code / Cursor)](#-5-ide--tooling-configuration-vs-code--cursor)
6. [🔐 Secret & Environment Variable Hygiene](#-6-secret--environment-variable-hygiene)
7. [📐 Reproducibility & Dependency Lock Math](#-7-reproducibility--dependency-lock-math)
8. [🧪 Verification Script: Health-Check Your Python Setup](#-8-verification-script-health-check-your-python-setup)
9. [✅ Advantages & Limitations of `uv` vs `venv` vs `conda`](#-9-advantages--limitations-of-uv-vs-venv-vs-conda)
10. [⚠️ Common Setup Mistakes & Fixes](#-10-common-setup-mistakes--fixes)
11. [🎤 Interview / Team Onboarding Points](#-11-interview--team-onboarding-points)
12. [⚡ Quick Revision](#-12-quick-revision)
13. [📖 Official Documentation & References](#-13-official-documentation--references)

---

## 🎯 1. Python Version Requirements & Compatibility

Modern `langgraph` requires **Python `>= 3.11`**. Using Python **3.12** or **3.13** gives you the best combination of performance, typing ergonomics (`type` aliases, `|` union syntax, `TypedDict` improvements), and wheel availability for scientific/AI libraries.

| Python Version | LangGraph Support | Status / Recommendation |
| :---: | :---: | :--- |
| **3.9 / 3.10** | ❌ Unsupported on modern releases | Upgrade immediately |
| **3.11** | ✅ Supported | Stable minimum baseline |
| **3.12** | ✅ Supported | **Recommended** (widest package wheel support) |
| **3.13** | ✅ Supported | Good choice for greenfield projects |

### Check Your Current Python Version

```powershell
# Windows (PowerShell)
python --version
py --list
```

```bash
# macOS / Linux
python3 --version
which python3
```

---

## ⚖️ 2. Choosing a Package & Environment Manager

| Tool | Speed | Lockfile | Python Version Management | Best For |
| :--- | :---: | :---: | :---: | :--- |
| **`uv`** *(Recommended)* | ⚡ Extremely fast | ✅ `uv.lock` | ✅ Built-in (`uv python install`) | Modern Python & AI projects |
| **`venv` + `pip`** | Moderate | Manual (`pip freeze`) | ❌ External | Zero extra installs / tutorials |
| **`poetry`** | Moderate | ✅ `poetry.lock` | ❌ External | Existing Poetry monorepos |
| **`conda` / `mamba`** | Moderate | ✅ `environment.yml` | ✅ Built-in | Heavy C/CUDA data science stacks |

```mermaid
flowchart LR
    START["Start New LangGraph Project"] --> Q{"Have uv installed?"}
    Q -- "Yes" --> UV["uv init + uv python pin 3.12 + uv add langgraph"]
    Q -- "No" --> Q2{"Want fastest modern setup?"}
    Q2 -- "Yes" --> INST["Install uv -> follow uv path"]
    Q2 -- "No" --> VENV["python -m venv .venv + pip install"]
```

---

## 🚀 3. Step-by-Step Setup with `uv` (Recommended)

### 3.1 Install `uv`

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 3.2 Initialize an Isolated Project

```bash
# Create project directory and scaffold pyproject.toml
mkdir langgraph-mastery-lab && cd langgraph-mastery-lab
uv init

# Install & pin Python 3.12 (no global conflict!)
uv python install 3.12
uv python pin 3.12

# Create virtual environment inside .venv/
uv venv
```

### 3.3 Activate Virtual Environment

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

> **Tip:** With `uv run python script.py`, you don't even have to manually activate `.venv`—`uv` automatically runs inside the project's locked environment!

---

## 🛠️ 4. Alternative Setup with Standard `venv` + `pip`

```powershell
# Windows (PowerShell)
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

```bash
# macOS / Linux
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

Verify isolation:

```bash
python -c "import sys; print(sys.executable); print(sys.version)"
# Should point to .../.venv/Scripts/python.exe (or .../.venv/bin/python)
```

---

## 💻 5. IDE & Tooling Configuration (VS Code / Cursor)

### Recommended Extensions

| Extension | Purpose |
| :--- | :--- |
| **Python** (Microsoft) | Interpreter selection, debugging, testing |
| **Pylance** | Strict static type checking for `TypedDict` / `Annotated` / `Command[Literal[...]]` |
| **Ruff** | Blazing-fast linting and formatting |
| **Jupyter** | Interactive graph visualization & notebook experiments |
| **Markdown Preview Mermaid Support** | Render Mermaid diagrams in local `.md` notes |

### Recommended `pyproject.toml` Quality Settings

```toml
[project]
name = "langgraph-mastery-lab"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = []

[dependency-groups]
dev = [
    "pytest>=8.0",
    "ruff>=0.8",
    "mypy>=1.13",
    "ipykernel>=6.29",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
```

---

## 🔐 6. Secret & Environment Variable Hygiene

Never hardcode API keys inside `.py` or `.ipynb` files. Store them in a local `.env` file and load them via `python-dotenv`:

```ini
# .env  (DO NOT COMMIT TO GIT!)
OPENAI_API_KEY="sk-your-openai-key"
ANTHROPIC_API_KEY="sk-ant-your-anthropic-key"
GOOGLE_API_KEY="your-google-ai-key"

# LangSmith Observability (Optional but strongly recommended)
LANGSMITH_TRACING=true
LANGSMITH_API_KEY="lsv2_your-langsmith-key"
LANGSMITH_PROJECT="langgraph-foundations"
```

```python
from dotenv import load_dotenv
load_dotenv()  # Reads .env into os.environ safely
```

---

## 📐 7. Reproducibility & Dependency Lock Math

If a project depends on $m$ unpinned packages and each drifts with probability $\delta$ between developer machines or CI/prod:

# Environment Drift Probability (Unpinned)

$$
P_{\text{drift}} = 1 - (1 - \delta)^{m}
$$

With $m = 30$ packages (typical LLM + vector DB stack) and $\delta = 0.05$:

$$
P_{\text{drift}} = 1 - 0.95^{30} \approx 0.785
$$

A **78.5% chance** of "works on my machine" failures! Using a lockfile (`uv.lock`) collapses $\delta \to 0$, ensuring deterministic rebuilds across Windows, macOS, Linux, and Docker.

---

## 🧪 8. Verification Script: Health-Check Your Python Setup

Save as `check_env.py` and run `python check_env.py`:

```python
import sys
import asyncio
import platform
from typing import TypedDict, Annotated

class SmokeState(TypedDict):
    ok: bool
    tags: Annotated[list[str], "meta"]

async def async_ping() -> str:
    await asyncio.sleep(0.01)
    return "async OK"

def main() -> None:
    print(f"OS       : {platform.system()} {platform.release()}")
    print(f"Python   : {sys.version.split()[0]}")
    print(f"Exec     : {sys.executable}")
    assert sys.version_info >= (3, 11), "Python >= 3.11 is required for LangGraph!"
    print(f"Async    : {asyncio.run(async_ping())}")
    print(f"Typing   : {SmokeState.__annotations__}")
    print("✅ Environment is ready for LangGraph installation!")

if __name__ == "__main__":
    main()
```

---

## ✅ 9. Advantages & Limitations of `uv` vs `venv` vs `conda`

| Tool | ✅ Key Advantage | ⚠️ Key Limitation |
| :--- | :--- | :--- |
| **`uv`** | 10–100x faster installs, built-in Python & lockfile manager | Newer tool (some legacy enterprise CI templates still expect pip) |
| **`venv` + `pip`** | Ships with Python, universally understood | Slow resolver, no automatic lockfile |
| **`conda`** | Handles non-Python C/CUDA libraries cleanly | Heavy disk footprint, slower dependency solver |

---

## ⚠️ 10. Common Setup Mistakes & Fixes

| ❌ Mistake | 🔍 Symptom | ✅ Fix |
| :--- | :--- | :--- |
| Installing into global system Python | Permission errors / conflicting versions | Always create & activate `.venv` |
| PowerShell script execution blocked | `Activate.ps1 cannot be loaded` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| Using Python 3.9/3.10 | `pip` installs old LangGraph or fails | Pin Python `3.12` via `uv python pin 3.12` |
| Missing `ipykernel` in Jupyter | Notebook can't see `.venv` packages | `uv add --dev ipykernel` and select `.venv` kernel |
| Committing `.env` to Git | Exposed API keys (billing abuse!) | Add `.env` to `.gitignore` and commit only `.env.example` |

---

## 🎤 11. Interview / Team Onboarding Points

- **Q1: Why is `TypedDict` + `Annotated` important before installing LangGraph?**  
  *LangGraph uses Python typing metadata to infer state schemas, validate transitions statically, and bind reducer functions via `Annotated[list, add_messages]`.*
- **Q2: Why pin dependencies with a lockfile in AI apps?**  
  *LLM SDKs evolve rapidly. Unpinned installs produce high drift probability ($1 - (1-\delta)^m$), breaking tool-calling formats or serialization silently.*

---

## ⚡ 12. Quick Revision

- **Minimum Python:** `>= 3.11` (**`3.12` recommended**).
- **Golden commands (`uv`):** `uv init` → `uv python pin 3.12` → `uv venv` → `uv run python check_env.py`.
- **Drift formula:** $P_{\text{drift}} = 1 - (1 - \delta)^m$.
- **Security rule:** Secrets in `.env` (gitignored), template keys in `.env.example`.

---

## 📖 13. Official Documentation & References

| Resource | URL |
| :--- | :--- |
| **uv Documentation** | https://docs.astral.sh/uv/ |
| **Python Official Downloads** | https://www.python.org/downloads/ |
| **LangGraph PyPI Requirements** | https://pypi.org/project/langgraph/ |
| **Previous Module** | [architecture-overview.md](../01-introduction-to-langgraph/architecture-overview.md) |
| **Next Recommended Note** | [installation.md](./installation.md) |

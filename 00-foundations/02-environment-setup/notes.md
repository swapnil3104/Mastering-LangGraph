# Notes — Environment Setup

> Comprehensive 19-section study and onboarding guide for `02-environment-setup`. Complements the four preserved deep-dive guides in this folder without duplicating them verbatim.

---

## 1. Introduction

Before building cyclic graphs, tool-calling agents, or persistence layers, you need a predictable Python environment. Most early LangGraph failures—`ImportError`, mismatched `pydantic` versions, accidentally committed API keys, or circular imports—stem from environment and layout issues rather than graph logic itself.

Companion deep-dive guides in this folder:
- [python-setup.md](./python-setup.md) — Python `>= 3.11`, `uv` vs `venv` vs `conda`, VS Code setup, and secret hygiene
- [installation.md](./installation.md) — Modular package matrix, checkpointers, CLI, and upgrade safety
- [project-structure.md](./project-structure.md) — Production folder tree, `langgraph.json`, and layered dependency flow
- [first-langgraph-program.md](./first-langgraph-program.md) — Detailed walkthrough from zero-key graph to memory-backed chatbot

---

## 2. What Is the Concept?

**Environment setup** for LangGraph combines four coordinated layers:

1. **Interpreter Baseline:** Python `>= 3.11` (3.11–3.13 widely supported; check latest package wheels on newer releases like 3.14).
2. **Isolated Virtual Environment:** A project-local `.venv/` managed by `uv` or `venv` so dependencies never collide with global system Python.
3. **Minimal Modular Dependencies:** Installing core orchestration (`langgraph`) separately from LLM provider SDKs, persistence adapters, and observability tools.
4. **Configuration & Diagnostics:** Separating secrets into `.env` (gitignored), documenting keys in `.env.example`, and verifying readiness with an automated smoke-test script.

---

## 3. Why It Is Important

- **Prevents "works on my machine" drift:** Locked versions (`uv.lock` or pinned `requirements.txt`) ensure every teammate and CI runner resolves identical `langgraph` and `langchain-core` releases.
- **Keeps attack and failure surface small:** Installing only the provider SDKs and checkpointers you actually use minimizes transitive dependency conflicts.
- **Protects credentials:** Keeping API keys outside source code prevents accidental leaks to Git history.
- **Accelerates debugging:** Running a fast diagnostic script isolates environment issues from application bugs in seconds.

---

## 4. Core Concepts & Terminology

| Term | Meaning in LangGraph Setup |
| :--- | :--- |
| **Virtual Environment (`.venv`)** | Isolated directory containing a dedicated Python binary and `site-packages` |
| **`uv`** | Fast Rust-based Python package manager, resolver, and virtual-env tool (`uv sync`, `uv add`, `uv run`) |
| **`pyproject.toml` / `uv.lock`** | Declarative project metadata and reproducible lockfile of exact resolved package versions |
| **Required vs Optional Packages** | Core packages needed to execute `StateGraph` (`langgraph`, `pydantic`) vs extras (`langchain`, `grandalf`, `pytest`, checkpointers) |
| **`importlib.metadata.version()`** | Standard-library call returning the installed PyPI distribution version without importing heavy modules |
| **Dynamic Import (`importlib.import_module`)** | Deferred import allowing diagnostics to print friendly `[MISSING]` messages instead of crashing with a traceback |
| **`langgraph.json`** | Manifest telling the LangGraph CLI/Studio where compiled graph entrypoints, Python dependencies, and `.env` live |
| **Secret Hygiene** | Keeping `.env` gitignored and committing only sanitized `.env.example` templates |

---

## 5. How It Works Internally

When Python resolves `import langgraph.graph`, it walks `sys.path` in order: current script directory, standard library, then the active virtual environment's `site-packages`. Two common failure modes happen here:

1. **Interpreter Mismatch:** Installing `langgraph` with global `pip`, then executing scripts with `.venv\Scripts\python.exe` (or vice versa). Always invoke Python and package installs from the **same** virtual environment (`uv run python ...` or `python -m pip install ...`).
2. **Distribution Name vs Import Name:** PyPI distribution names (hyphens, e.g., `langchain-core`, `python-dotenv`) differ from Python import names (underscores, e.g., `langchain_core`, `dotenv`). `importlib.metadata.version()` uses the **PyPI distribution name**, which is why [`code/01_setup_verification.py`](./code/01_setup_verification.py) stores `"langchain-core"` and `"python-dotenv"`.

Using `importlib.import_module("langgraph.graph")` inside `run_smoke_graph()` ensures the verification script still completes all checks and returns exit code `1` gracefully if `langgraph` is missing.

---

## 6. Architecture & Execution Flow

The diagnostic flow executed by [`code/01_setup_verification.py`](./code/01_setup_verification.py):

```mermaid
flowchart TD
    S(["Start main()"]) --> PY["check_python_version()\nsys.version_info >= (3, 11)"]
    PY --> REQ["check_packages(REQUIRED_PACKAGES)\nlanggraph, pydantic"]
    REQ --> OPT["check_packages(OPTIONAL_PACKAGES)\nlangchain, langchain-core, python-dotenv, grandalf, pytest"]
    OPT --> GATE{"req_ok == True?"}
    GATE -->|"No"| SKIP["Print [SKIP] smoke graph"]
    GATE -->|"Yes"| SMOKE["run_smoke_graph()\nimportlib -> StateGraph(PingState)\ninvoke({'message': 'ping'})"]
    SKIP --> RES{"py_ok and req_ok and graph_ok?"}
    SMOKE --> RES
    RES -->|"Yes"| OK["Exit 0: Environment ready"]
    RES -->|"No"| FAIL["Exit 1: Fix [FAIL]/[MISSING] items"]
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Tool | Usage | Role in Environment Setup |
| :--- | :--- | :--- |
| `sys.version_info[:3]` | Python stdlib | Reads `(major, minor, micro)` to enforce `>= 3.11` |
| `importlib.metadata.version(dist)` | Python stdlib | Queries exact installed version of a PyPI distribution |
| `importlib.metadata.PackageNotFoundError` | Exception | Signals a missing package cleanly without traceback |
| `importlib.import_module("langgraph.graph")` | Python stdlib | Dynamically loads `StateGraph`, `START`, `END` for smoke test |
| `uv init` / `uv add` / `uv sync` / `uv run` | CLI (`uv`) | Scaffolds, locks, installs, and executes inside `.venv` |
| `python -m venv .venv` | Python stdlib CLI | Built-in virtual environment creator (no extra tools required) |
| `python -m pip install -U langgraph` | Package installer | Installs/upgrades LangGraph using the exact target interpreter |
| `langgraph dev` | LangGraph CLI | Starts local dev server & Studio UI from `langgraph.json` |

---

## 8. Syntax & Code Explanations

Key excerpts from [`code/01_setup_verification.py`](./code/01_setup_verification.py):

```python
REQUIRED_PACKAGES: list[str] = ["langgraph", "pydantic"]
OPTIONAL_PACKAGES: list[str] = [
    "langchain",
    "langchain-core",
    "python-dotenv",
    "grandalf",
    "pytest",
]
```

- Separating `REQUIRED_PACKAGES` from `OPTIONAL_PACKAGES` ensures learners can verify offline core functionality immediately without installing every LLM provider SDK.

```python
for pkg in packages:
    try:
        version = importlib.metadata.version(pkg)
        print(f"[OK] {pkg} == {version}")
    except importlib.metadata.PackageNotFoundError:
        label = "MISSING" if required else "OPTIONAL (not installed)"
        print(f"[{label}] {pkg}")
        if required:
            all_ok = False
```

- Only missing **required** packages flip `all_ok` to `False`; missing optional packages remain informative warnings.

```python
def main() -> int:
    ...
    if py_ok and req_ok and graph_ok:
        print("\nEnvironment is ready for Mastering LangGraph!")
        return 0
    print("\nFix the [FAIL]/[MISSING] items above and re-run this script.")
    return 1
```

- Returning explicit integer exit codes (`0` success, `1` failure) makes the script CI-friendly and composable in shell checks.

---

## 9. Step-by-Step Implementation

### Option A: Recommended Setup with `uv`

1. Verify Python or let `uv` manage it: `uv python install 3.12`
2. Create an isolated environment: `uv venv`
3. Activate on Windows PowerShell: `.venv\Scripts\Activate.ps1` (macOS/Linux: `source .venv/bin/activate`)
4. Install minimal packages: `uv pip install -U langgraph pydantic python-dotenv` (or `uv add` in a `pyproject.toml` project)
5. Copy `.env.example` to `.env` and fill in provider keys only when running LLM lessons.
6. Run verification: `python 00-foundations/02-environment-setup/code/01_setup_verification.py`

### Option B: Standard `venv` + `pip`

1. Create environment: `python -m venv .venv`
2. Activate on Windows PowerShell: `.venv\Scripts\Activate.ps1` (macOS/Linux: `source .venv/bin/activate`)
3. Upgrade `pip` and install core packages: `python -m pip install -U pip langgraph pydantic python-dotenv`
4. Verify: `python 00-foundations/02-environment-setup/code/01_setup_verification.py`

For full VS Code settings, optional checkpointer extras, and `langgraph.json` templates, see [python-setup.md](./python-setup.md), [installation.md](./installation.md), and [project-structure.md](./project-structure.md).

---

## 10. Practical Examples

### Check Active Interpreter Path (Windows PowerShell)

```powershell
python -c "import sys; print(sys.executable)"
# Expect path ending in .venv\Scripts\python.exe
```

### Run the Repository Verification Script

```powershell
python 00-foundations/02-environment-setup/code/01_setup_verification.py
```

### Confirm `.env` Is Ignored by Git

```powershell
Copy-Item .env.example .env
git status --ignored -s .env
```

---

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in the static audit environment where these notes were verified. Both passing and missing-package outputs are shown below as illustrative examples.

**Illustrative output when all core packages are installed (exit code `0`):**

```text
=== LangGraph Environment Verification ===
[OK] Python version: 3.12.8 (requires >= 3.11)
[OK] langgraph == 1.0.x
[OK] pydantic == 2.x.x
[OK] langchain == 1.0.x
[OK] langchain-core == 1.0.x
[OK] python-dotenv == 1.x.x
[OPTIONAL (not installed)] grandalf
[OK] pytest == 8.x.x
[OK] Smoke graph result: {'message': 'ping -> pong'}

Environment is ready for Mastering LangGraph!
```

**Illustrative output before `langgraph` is installed (exit code `1`):**

```text
=== LangGraph Environment Verification ===
[OK] Python version: 3.14.3 (requires >= 3.11)
[MISSING] langgraph
[OK] pydantic == 2.x.x
[OPTIONAL (not installed)] langchain
[OPTIONAL (not installed)] langchain-core
[OPTIONAL (not installed)] python-dotenv
[OPTIONAL (not installed)] grandalf
[OPTIONAL (not installed)] pytest
[SKIP] Smoke graph skipped because required packages are missing.

Fix the [FAIL]/[MISSING] items above and re-run this script.
```

---

## 12. Real-World Applications

- **Team onboarding:** A single verification script cuts setup debugging from hours to one command.
- **CI/CD pipelines:** Failing fast on Python version or missing packages before running expensive integration suites.
- **Docker & cloud builds:** Installing only `langgraph` plus the exact checkpointer (e.g., `langgraph-checkpoint-postgres`) keeps container images small and fast to deploy.
- **Multi-project workstations:** Preventing version conflicts between legacy `0.x` prototypes and modern `langgraph>=1.0.0` services.

---

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Reproducible environments across Windows, macOS, and Linux | Initial setup overhead compared to installing globally |
| Clear separation between required core and optional extras | Older dependencies may lag on bleeding-edge Python releases (e.g., 3.14 wheels) |
| Fast offline smoke-test catches broken installs without API cost | Does not verify external LLM API keys or network firewalls by default |
| Clean layered layout scales directly into LangGraph Studio/CLI | Over-structuring a quick 1-file experiment can feel verbose |

---

## 14. Common Mistakes & Troubleshooting

| Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| `ModuleNotFoundError: No module named 'langgraph'` | Package installed into global Python instead of `.venv` | Activate `.venv` and run `python -m pip install -U langgraph` |
| PowerShell blocks `Activate.ps1` | Windows execution policy restriction | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` or invoke `.venv\Scripts\python.exe` directly |
| `draw_ascii()` fails with missing dependency | Optional `grandalf` package not installed | Install `grandalf` or use `draw_mermaid()` (no extra dependency) |
| `.env` shows up in `git status` | Missing `.env` rule in `.gitignore` | Add `.env` to `.gitignore` and never commit secrets |
| Circular `ImportError` between `nodes.py` and `graph.py` | Importing `graph` inside `nodes.py` | Keep dependency flow strictly unidirectional: `state` → `tools`/`prompts` → `nodes` → `graph` |
| Wheel build failures on newest Python minor version | Native extension not yet published for latest Python | Pin Python 3.12 (e.g., `uv python pin 3.12`) for maximum compatibility |

---

## 15. Best Practices

1. **Always use `python -m pip` (or `uv`)** rather than bare `pip` to guarantee interpreter alignment.
2. **Pin a Python version (3.12 recommended)** for reliable wheel availability across `langgraph`, `pydantic`, and database drivers.
3. **Start minimal:** Install `langgraph` and `python-dotenv` first; add provider packages (`langchain-openai`, `langchain-anthropic`, `langchain-google-genai`, etc.) only when needed.
4. **Commit `.env.example`, never `.env`:** Document expected variable names with dummy placeholders.
5. **Validate early in CI:** Run `01_setup_verification.py` right after installing dependencies.

---

## 16. Comparison with Related Concepts

| Tool | Speed | Lockfile | Isolation | Best Fit |
| :--- | :--- | :--- | :--- | :--- |
| **`uv`** | Very fast (Rust) | Native (`uv.lock`) | Managed `.venv` | Recommended default for modern LangGraph projects |
| **`venv` + `pip`** | Moderate | Manual (`pip freeze`) | Built-in `.venv` | Zero-extra-tool environments and restricted corporate machines |
| **`conda`** | Slower | `environment.yml` | Full non-Python binaries | Data-science stacks needing CUDA/C++ system libraries |

See [python-setup.md](./python-setup.md) for the complete comparison table and reproducibility equations.

---

## 17. Key Takeaways

- Require **Python `>= 3.11`** (3.12 is the safest all-round baseline) inside an isolated `.venv`.
- Keep dependencies modular: core (`langgraph`, `pydantic`) vs integrations vs checkpointers vs dev tools.
- PyPI distribution names (`langchain-core`) differ from import names (`langchain_core`); `importlib.metadata` checks distribution names.
- Treat `.env` strictly as local secret storage and organize code in a unidirectional layered architecture.
- Always run `01_setup_verification.py` before debugging application-level graph errors.

---

## 18. Interview Questions & Answers

**Q1: Why is `python -m pip install` safer than running `pip install` directly?**  
A: Bare `pip` can resolve to a different Python installation than `python` on your `PATH`. Calling `python -m pip` guarantees packages are installed into the exact interpreter that executes your code.

**Q2: How do you prevent circular imports in a production LangGraph codebase?**  
A: Enforce a one-way dependency graph: `state.py` defines schemas only, `tools.py` and `prompts.py` hold leaf utilities, `nodes.py` imports state/tools/prompts, and `graph.py` wires nodes together and exports the compiled graph.

**Q3: Why does `01_setup_verification.py` load `langgraph.graph` using `importlib.import_module` instead of a top-level import?**  
A: A top-level import would crash immediately with `ModuleNotFoundError` before checking Python version or listing every missing package. Dynamic loading lets the script print a complete, structured report and exit with code `1`.

**Q4: Which files should and should not be committed to Git in a LangGraph project?**  
A: Commit `pyproject.toml`, lockfiles (`uv.lock`), `langgraph.json`, source code, tests, and a sanitized `.env.example`. Never commit `.env`, `.venv/`, `__pycache__/`, or local SQLite checkpoint databases.

**Q5: What role does `langgraph.json` serve?**  
A: It declares the project's graph module paths (e.g., `"agent": "./src/graph.py:app"`), dependencies, Python version, and `.env` path so `langgraph dev` and deployment platforms can load and serve graphs consistently.

---

## 19. Official Documentation & References

- [LangGraph Installation Guide](https://docs.langchain.com/oss/python/langgraph/install)
- [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [uv Documentation](https://docs.astral.sh/uv/)
- [Python `venv` Documentation](https://docs.python.org/3/library/venv.html)
- [Python `importlib.metadata` Documentation](https://docs.python.org/3/library/importlib.metadata.html)
- [Repository Installation Guide](../../docs/INSTALLATION.md)

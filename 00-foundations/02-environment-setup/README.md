# 02 — Environment Setup

> Configure a clean, reproducible Python `>= 3.11` environment using `uv` or `venv`, install minimal LangGraph dependencies safely, organize production-ready project layouts, and verify everything with a diagnostic script.

---

## 🎯 Overview

Reliable agent engineering starts with a reproducible local environment. `02-environment-setup` walks you through Python version selection, virtual environment isolation, modular package installation (`langgraph`, `langchain-core`, optional checkpointers and provider SDKs), secret hygiene (`.env` / `.gitignore`), repository structure (`langgraph.json`), and automated verification via `code/01_setup_verification.py`.

---

## 🎓 Learning Objectives

By the end of this lesson, you will be able to:

1. Verify Python `>= 3.11` and isolate dependencies in a project-scoped `.venv` using `uv` (recommended) or standard `venv` + `pip`.
2. Distinguish **core required packages** (`langgraph`, `pydantic`) from optional ecosystem integrations, checkpointers, and CLI tools.
3. Structure a LangGraph project cleanly to avoid circular imports and support LangGraph CLI/Studio via `langgraph.json`.
4. Protect API keys and tracing secrets using `.env`, `.env.example`, and `.gitignore`.
5. Run and interpret [code/01_setup_verification.py](./code/01_setup_verification.py) to validate both imports and a live `StateGraph` smoke test.

---

## 📋 Prerequisites

- Command-line familiarity (Windows PowerShell, macOS Terminal, or Linux shell).
- Git installed locally for repository tracking and `.gitignore` verification.
- Internet access when installing packages from PyPI (offline verification works once packages are installed).

---

## 🧩 Concepts Covered

- Python `>= 3.11` runtime compatibility and virtual environment isolation
- Package management trade-offs: `uv` vs `venv` + `pip` vs `conda`
- Modular LangGraph dependency installation (core vs provider SDKs vs checkpointers vs dev tools)
- Layered project layout separating `state`, `nodes`, `tools`, `prompts`, and `graph` wiring
- Secret hygiene (`.env`, `.env.example`, `.gitignore`) and LangSmith environment toggles
- Programmatic environment verification via `importlib` and `importlib.metadata`

---

## 🗺️ Complete Lesson Navigation

Every file in `02-environment-setup/` is listed below:

| File | Category | Description |
| :--- | :--- | :--- |
| [README.md](./README.md) | Index | Lesson overview, objectives, navigation table, and verification command |
| [notes.md](./notes.md) | Study Notes | Comprehensive 19-section study guide covering setup internals and troubleshooting |
| [python-setup.md](./python-setup.md) | Deep-Dive Guide | Python `>= 3.11`, `uv` vs `venv`, IDE setup, and secret hygiene |
| [installation.md](./installation.md) | Deep-Dive Guide | Modular package installation matrix, checkpointers, CLI, and safe upgrades |
| [project-structure.md](./project-structure.md) | Deep-Dive Guide | Prototype vs production folder layout, `langgraph.json`, and layered imports |
| [first-langgraph-program.md](./first-langgraph-program.md) | Deep-Dive Guide | Complete first-program walkthrough with conditional routing, memory, and streaming |
| [code/01_setup_verification.py](./code/01_setup_verification.py) | Runnable Code | Diagnostic script checking Python version, packages, and smoke-test graph |
| [references.md](./references.md) | References | Official LangGraph install docs, `uv`/`venv` references, and v1.0 package notes |

---

## 🪜 Recommended Learning Sequence

1. Read [notes.md](./notes.md) for the consolidated setup workflow, diagnostics architecture, and troubleshooting table.
2. Work through the four preserved deep-dive guides in sequence:
   - [python-setup.md](./python-setup.md) → [installation.md](./installation.md) → [project-structure.md](./project-structure.md) → [first-langgraph-program.md](./first-langgraph-program.md)
3. Execute [code/01_setup_verification.py](./code/01_setup_verification.py) inside your activated virtual environment.
5. Bookmark [references.md](./references.md) for official install and tooling links.

---

## ▶️ Run Verification

From the repository root:

```bash
python 00-foundations/02-environment-setup/code/01_setup_verification.py
```

When everything is configured properly, the script exits with code `0` and prints `[OK]` for Python, required packages, and the smoke-test graph.

---

## 🏋️ Exercises Overview & Expected Outcomes

The exercises in `exercises/` *(omitted in current layout)* cover:

- **Beginner:** Execute the verification script inside `.venv`, confirm exit code `0`, and verify `.env` is ignored by Git.
- **Intermediate:** Extend the verification script to check for `ruff`, `langgraph-checkpoint-sqlite`, or optional `LANGSMITH_TRACING` flags and test graceful failure reporting.
- **Advanced:** Scaffold a minimal multi-module LangGraph project (`state.py`, `nodes.py`, `graph.py`, `langgraph.json`, `pyproject.toml`) with zero circular imports and unit-testable node functions.

By completing them, you will have a repeatable setup workflow suitable for both personal experiments and team production repositories.

---

## 📖 Official Documentation Links

- [LangGraph Installation Guide](https://docs.langchain.com/oss/python/langgraph/install)
- [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [uv Documentation](https://docs.astral.sh/uv/)
- [Python `venv` Standard Library Docs](https://docs.python.org/3/library/venv.html)
- [Repository Installation Guide](../../docs/INSTALLATION.md)

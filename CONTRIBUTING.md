# 🤝 Contributing to Mastering LangGraph

Thank you for your interest in contributing to **Mastering LangGraph**! Because this repository is actively under development and updated daily, clear contributions—notes, diagrams, runnable examples, typo fixes, tests, and real-world projects—are warmly welcomed.

---

## 📑 Table of Contents

1. [🎯 Ways to Contribute](#-1-ways-to-contribute)
2. [🧭 Contribution Workflow](#-2-contribution-workflow)
3. [📝 Markdown Notes Style Guide](#-3-markdown-notes-style-guide)
4. [🐍 Python Code & Testing Standards](#-4-python-code--testing-standards)
5. [🔖 Commit Message Convention](#-5-commit-message-convention)
6. [✅ Pull Request Checklist](#-6-pull-request-checklist)

---

## 🎯 1. Ways to Contribute

| Contribution Type | Examples |
| :--- | :--- |
| **Documentation & Notes** | Fix typos, clarify explanations, add tables, expand interview Q&As |
| **Diagrams & Visuals** | Add Mermaid flowcharts, sequence diagrams, or SVG/PNG assets under `assets/` |
| **Code Examples** | Add runnable Python `3.11+` snippets using modern LangGraph APIs |
| **Unit / Integration Tests** | Add deterministic tests in `tests/unit/` or `tests/integration/` (no paid API calls!) |
| **Projects & Exercises** | Propose capstone projects in `15-real-world-projects/` or quizzes in `16-practice-and-assessments/` |
| **Issue Reports** | Report outdated API syntax, broken links, or request new topics |

---

## 🧭 2. Contribution Workflow

```mermaid
flowchart LR
    F["1. Fork Repo"] --> B["2. Create Feature Branch"]
    B --> E["3. Edit Notes / Code / Tests"]
    E --> T["4. Run Checks & pytest"]
    T --> C["5. Commit (Conventional)"]
    C --> P["6. Push & Open PR"]
```

```bash
# 1. Fork on GitHub, then clone your fork
git clone https://github.com/<your-username>/Mastering-LangGraph.git
cd Mastering-LangGraph

# 2. Set up environment (Python >= 3.11)
uv venv
uv pip install -e ".[dev]"

# 3. Create a descriptive branch
git checkout -b docs/add-state-reducers-guide

# 4. Run linters and tests
ruff check .
pytest
```

---

## 📝 3. Markdown Notes Style Guide

Every learning note in this repository follows a consistent structure:

1. **Title with Emoji:** `# <emoji> Topic Title`
2. **Table of Contents:** Clickable anchors + numbered sections
3. **Visuals:** Use ` ```mermaid ` diagrams (quote labels containing parentheses/brackets)
4. **Structured Comparisons:** Prefer Markdown tables for differences, matrices, and summaries
5. **Formulas:** Use `$$ ... $$` display blocks with clear `#` headings where math adds intuition
6. **Practicality:** Include modern syntax-highlighted code blocks, best practices, common mistakes, and interview Q&As
7. **Closing Sections:** End with **Quick Revision** and **Official Documentation & References**

> ⚠️ **Avoid outdated LangChain/LangGraph patterns** (e.g., legacy `LLMChain`, `AgentExecutor`, or deprecated imports). Reference [docs.langchain.com](https://docs.langchain.com).

---

## 🐍 4. Python Code & Testing Standards

- Target **Python `>= 3.11`** with clear type hints (`TypedDict`, `Annotated`, `Literal`).
- Never hardcode API keys or secrets—load them via `python-dotenv` from `.env`.
- Keep unit tests **100% deterministic and offline** (mock LLM calls or use fake runnables).
- Format and lint with `ruff` before committing.

---

## 🔖 5. Commit Message Convention

We follow **Conventional Commits**:

| Prefix | When to Use | Example |
| :--- | :--- | :--- |
| `feat:` | New module, example, or runnable project | `feat: add supervisor multi-agent example` |
| `docs:` | New or updated Markdown notes, diagrams, README | `docs: expand reducers section in module 02` |
| `fix:` | Bug fix, broken link, outdated API fix | `fix: update deprecated checkpointer import` |
| `test:` | Adding or fixing unit/integration tests | `test: add thread isolation test` |
| `chore:` | Tooling, deps, `.gitignore`, CI config | `chore: pin ruff rules in pyproject.toml` |

---

## ✅ 6. Pull Request Checklist

- [ ] Changes live in the correct module folder (`00-foundations/` through `17-reference-and-cheatsheets/`).
- [ ] All relative Markdown links resolve cleanly.
- [ ] Code fences and Mermaid blocks are properly closed and valid.
- [ ] No `.env`, API keys, or local DB files (`*.db`, `*.sqlite`) are staged.
- [ ] `pytest` and `ruff check .` pass locally (if Python files were modified).
- [ ] `CHANGELOG.md` updated for notable additions (optional for minor typo fixes).

Thank you for helping make **Mastering LangGraph** better every day! 🚀

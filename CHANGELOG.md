# 📜 Changelog

All notable changes to **Mastering LangGraph** are documented in this file.  
This project adheres to [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [1.0.0] - 2026-12-23

### Added
- Completed all **18 curriculum modules** (`00-foundations/` through `17-reference-and-cheatsheets/`), targeting **`langgraph >= 1.0.0`** and **`langchain >= 1.0.0`**:
  - `140` comprehensive `notes.md` guides with Mermaid architecture diagrams, code walkthroughs, troubleshooting, best practices, and interview Q&As.
  - `150` syntax-verified Python scripts (including offline deterministic examples across every lesson and all 10 capstone projects in `15-real-world-projects/`).
  - Curated `references.md` guides contrasting current v1.0 APIs with deprecated v0.x patterns.
  - Complete quick-reference suite under `17-reference-and-cheatsheets/`.

### Changed
- Updated root `README.md`, `docs/ROADMAP.md`, and `CONTRIBUTING.md` to reflect the completed curriculum.
- Removed stale `exercises/` links and redundant `.gitkeep` placeholders from populated `code/` directories.
- Verified `0` broken relative Markdown links, `0` unbalanced code fences, and `150/150` passing `py_compile` checks.

---

## [0.2.0] - 2026-12-22

### Added
- Full repository scaffold covering all 18 curriculum modules (`00-foundations/` through `17-reference-and-cheatsheets/`).
- Root governance and project configuration files (`LICENSE`, `CONTRIBUTING.md`, `CHANGELOG.md`, `pyproject.toml`, `requirements.txt`, `.env.example`, `.gitignore`).
- Core documentation suite under `docs/` (`ROADMAP.md`, `PREREQUISITES.md`, `INSTALLATION.md`, `LEARNING_GUIDE.md`, `GLOSSARY.md`, `RESOURCES.md`).
- Organized `assets/` subdirectories (`diagrams/`, `flowcharts/`, `architecture/`, `illustrations/`, `screenshots/`).
- Automated testing foundation under `tests/` (`conftest.py`, `unit/test_foundations_smoke.py`, `integration/test_checkpointing_smoke.py`).

---

## [0.1.0] - 2026-12-22

### Added
- Initial root `README.md` with hero banner (`assets/banner.jpg`), badges, and AI Learning Ecosystem section.
- Complete `00-foundations/` module with 13 deep-dive Markdown guides.

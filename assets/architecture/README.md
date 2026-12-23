# Architecture Diagrams

Store **system architecture blueprints** referenced across modules—such as Pregel runtime layers, multi-agent supervisor/hierarchical topologies, persistence backends, Docker/Postgres deployment architectures, and LangSmith observability pipelines.

## Conventions

- **Format:** Prefer SVG (`.svg`) for crisp scaling on light and dark GitHub themes; keep source Mermaid (`.mmd`) definitions inside each lesson's `diagrams/` folder when applicable.
- **Naming:** `<module-num>-<system>-architecture.svg` (e.g., `10-supervisor-architecture.svg`, `13-langgraph-server-architecture.svg`).
- **Accessibility:** Add descriptive alt text when embedding diagrams in Markdown (`![Supervisor Multi-Agent Architecture](../../assets/architecture/10-supervisor-architecture.svg)`).
- **Maintenance:** Update diagrams whenever the corresponding code example or topology changes.

# Flowcharts

Store exported **workflow and control-flow diagrams** illustrating conditional routing, cyclic retry/reflection loops, fan-out/fan-in parallel branches, `Send` map-reduce patterns, and human-in-the-loop `interrupt()` flows.

## Conventions

- **Format:** Prefer SVG (`.svg`) or clean PNG (`.png`) exports generated from verified Mermaid definitions.
- **Naming:** `<module-num>-<workflow-name>-flow.svg` (e.g., `04-conditional-routing-flow.svg`, `09-hitl-approval-flow.svg`).
- **Accuracy:** Every node label and conditional branch should match the exact node names and edge labels used in the lesson's Python code.

# 06 — Code Review Agent

> Part of [15 — Real-World Projects](../README.md).

## Overview

An automated **Code Review & Patch-Verify Agent** built with LangGraph. Given a pull request containing Python files/snippets, it parses the changes, fans out three specialist analyzers in parallel via `Send` (**AST style/quality**, **security scanner**, and **logic/bug detector**), merges and deduplicates findings by severity, attempts a bounded **auto-patch → sandbox verify** loop for safe fixes, pauses with **`interrupt()`** for human security sign-off when high/critical vulnerabilities remain, and emits a structured Markdown PR review report.

## Learning Objectives

- Combine Python `ast` static analysis with LangGraph `Send` map-reduce parallelism.
- Implement a bounded **patch → syntax & unit-test verify** self-healing cycle.
- Deduplicate and prioritize findings across concurrent specialist analyzers.
- Trigger `interrupt()` human sign-off specifically for high/critical security findings.

## Prerequisites

- Familiarity with `StateGraph`, `Send`, `Command`, `interrupt()`, and `operator.add` reducers.
- Python 3.10+ (`ast` stdlib) and `langgraph>=1.0.0` (no API keys or network required).

## Concepts & Patterns Used

- **Parallel Specialist Analyzers (`Send`):** `style`, `security`, and `logic` run concurrently in one superstep.
- **Deterministic Static Inspection:** Uses Python's real `ast.parse` / `ast.walk` (no unsafe execution of untrusted PR code!).
- **Patch–Verify Loop:** Generates safe auto-patches (e.g., replacing bare `except:` or unsafe `eval(`) and verifies syntax with `ast.parse` + mock test checks.
- **Human Security Gate:** High/critical findings pause via `interrupt()` so a human reviewer approves or blocks merge.

## Project Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Full PR review blueprint, Mermaid diagram, sandbox security notes, and interview Q&A |
| [code/01_code_review_agent.py](./code/01_code_review_agent.py) | Offline-runnable AST-powered code review & patch-verify agent with `interrupt()` gate |
| [references.md](./references.md) | Curated official LangGraph docs and v1 migration notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to understand analyzer fan-out, safe AST-only verification, and escalation thresholds.
2. Inspect [code/01_code_review_agent.py](./code/01_code_review_agent.py) and trace how findings flow from parallel analyzers into patching and human sign-off.
3. Run the script locally and verify the generated Markdown PR report and all assertions.

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 15-real-world-projects/06-code-review-agent/code/01_code_review_agent.py
```

## Expected Outcomes

- Flags a real `eval()` security issue, a bare `except:` reliability bug, and a missing docstring style issue via real `ast` parsing.
- Auto-patches the bare `except:` to `except Exception:`, validates syntax via `ast.parse`, and pauses with `interrupt()` for human approval on the critical `eval()` security finding.

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

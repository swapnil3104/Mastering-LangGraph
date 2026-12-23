# 08 — Document Processing Agent

> Part of [15 — Real-World Projects](../README.md).

## Overview

A multi-stage **Intelligent Document Processing (IDP) Agent** built with LangGraph for invoices, contracts, and structured business documents. It runs an **OCR quality gate**, classifies the document type, fans out parallel chunk/page extraction via `Send`, validates extracted fields against **strict business rules** (for example, verifying `line items sum + tax == total`), scores overall extraction confidence, routes low-confidence or discrepant documents to a **human-in-the-loop (`interrupt()`) review queue**, and exports a clean JSON payload with a full audit log.

## Learning Objectives

- Gate downstream LLM/extractor calls with an early OCR/input quality check to prevent garbage-in/garbage-out.
- Extract fields concurrently across multi-page/multi-chunk documents using `Send` and `operator.add`.
- Encode deterministic financial/business-rule cross-checks (`subtotal + tax == total`) independent of model confidence scores.
- Route exceptions to an `interrupt()` review queue where human operators patch specific fields and resume export.

## Prerequisites

- Familiarity with `StateGraph`, `Send`, `Command`, `interrupt()`, `context_schema`, and reducers.
- Python 3.10+ and `langgraph>=1.0.0` (only needed to run the script; no API keys or network required).

## Concepts & Patterns Used

- **Quality Gate:** Low-readability scans exit early to human review instead of wasting extraction tokens.
- **Parallel Page Extraction (`Send`):** Each page/chunk extracts typed key/value pairs + confidence scores concurrently.
- **Business-Rule Validation:** Mathematical cross-checks catch silent OCR errors (like `$100` misread as `$180`) even when model confidence looks high.
- **Human-in-the-Loop Exception Handling:** `interrupt()` surfaces *only* low-confidence or discrepant fields so operators fix exceptions quickly and resume cleanly.

## Project Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Full IDP architecture blueprint, Mermaid diagram, production OCR notes, and interview Q&A |
| [code/01_document_processing_agent.py](./code/01_document_processing_agent.py) | Offline-runnable invoice IDP pipeline with `Send` extraction, rule check, and HITL correction |
| [references.md](./references.md) | Curated official LangGraph docs and v1 migration notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to understand why business-rule reconciliation matters alongside confidence scores.
2. Trace [code/01_document_processing_agent.py](./code/01_document_processing_agent.py) across a clean auto-approved invoice and a discrepant invoice requiring HITL correction.
3. Run the script locally and verify both exported JSON records and all assertions.

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 15-real-world-projects/08-document-processing-agent/code/01_document_processing_agent.py
```

## Expected Outcomes

- Auto-exports a high-confidence, reconciled invoice with `review_status="auto_approved"`.
- Catches a math discrepancy (`line_items=100.00 + tax=10.00 != total=125.00`) on a second invoice, pauses via `interrupt()`, applies the operator's corrected total (`110.00`), re-validates, and exports with `review_status="human_corrected"`.

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

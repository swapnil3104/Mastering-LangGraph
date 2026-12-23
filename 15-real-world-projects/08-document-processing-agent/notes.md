# Notes — Document Processing Agent

> Module: **15 — Real-World Projects** | Project: **08 — Document Processing Agent**

## 1. Introduction

Accounts payable, legal, and operations teams process thousands of PDFs, scans, and invoices every week. Pure OCR produces messy text; pure LLM extraction silently misreads digits (`8` vs `0`) with high confidence. A production **Document Processing Agent (IDP)** orchestrates quality gating, document classification, parallel page extraction, deterministic accounting cross-checks, and human-in-the-loop (HITL) exception correction—turning an error-prone manual process into a straight-through-processing (STP) pipeline.

## 2. Problem Statement & Scope

**Problem:** Ingest multi-page business documents, extract structured fields with per-field confidence, enforce business-rule integrity (`subtotal + tax == total`), pause only defective or low-confidence documents for human correction, and export validated JSON records with a full provenance log.

**In Scope:**
- OCR quality threshold check driven by `context_schema` (`min_ocr_quality`, `min_confidence`).
- Document classification (`invoice`, `contract`, `unknown`).
- Parallel page/chunk extraction via `Send` and `operator.add`.
- Deterministic field merging + reconciliation rule validation (`sum(line_items) == subtotal`, `subtotal + tax == total`).
- HITL `interrupt()` exception queue supporting targeted field overrides from human reviewers.
- Re-validation after human correction before final JSON export.

**Out of Scope (offline capstone):**
- Binary PDF rasterization, live Vision-LLM OCR APIs, and ERP webhooks (covered conceptually under production deployment).

## 3. Why LangGraph Fits

- **Straight-Through Processing + Exception Loop:** Clean documents fly straight to `export_json`; only failed validations or low-confidence scans pause at `human_review`.
- **Parallel Multi-Page Extraction (`Send`):** A 12-page contract or multi-page invoice extracts all pages concurrently in one superstep.
- **Re-Validate After Human Edit:** After `interrupt()` applies human corrections, routing back to `validate_rules` guarantees even human typos can't bypass accounting invariants!

## 4. Core Concepts & State Schema Design

- **`IdpContext` (immutable `dataclass`):**
  - `min_ocr_quality: float = 0.70`
  - `min_confidence: float = 0.85`
- **`IdpState` (`TypedDict`):**
  - `doc_id`: unique document identifier.
  - `pages`: list of `{"page": int, "text": str, "ocr_quality": float}`.
  - `doc_type`: `"invoice" | "contract" | "unknown"`.
  - `raw_extractions`: `Annotated[list[dict[str, Any]], operator.add]` collecting parallel `Send` page outputs.
  - `extracted`: merged structured dictionary (`vendor`, `invoice_no`, `subtotal`, `tax`, `total`, `line_items`).
  - `avg_confidence`: float average of extracted field confidences.
  - `rule_errors`: list of business-rule violations.
  - `review_status`: `"auto_approved" | "human_corrected" | "rejected"`.
  - `human_edits`: dict of reviewer overrides.
  - `exported_json`: final validated JSON string.
  - `audit_log`: `Annotated[list[str], operator.add]`.

## 5. How It Works Internally

1. **`check_ocr_quality`:** Computes average `ocr_quality` across pages. If below `runtime.context.min_ocr_quality`, routes straight to `human_review` (saving extraction cost on blurry scans).
2. **`classify_document`:** Inspects page 1 text to classify as `invoice`, `contract`, or `unknown`.
3. **`dispatch_pages` (`Send`):** Emits one `Send("extract_page", ...)` per page so multi-page documents extract concurrently.
4. **`extract_page`:** Extracts regex/structured key-value fields (`vendor`, `invoice_no`, `item`, `subtotal`, `tax`, `total`) plus mock per-page confidence scores.
5. **`merge_and_validate`:** Merges parallel page dicts into `extracted`, computes `avg_confidence`, and checks:
   - Required fields present (`vendor`, `invoice_no`, `total`).
   - `abs(sum(line_items) - subtotal) < 0.01`.
   - `abs((subtotal + tax) - total) < 0.01`.
   - `avg_confidence >= runtime.context.min_confidence`.
   - If clean → `Command(goto="export_json")`.
   - If any rule error or low confidence → `Command(goto="human_review")`.
6. **`human_review`:** Calls `interrupt({"doc_id": ..., "extracted": ..., "rule_errors": ..., "avg_confidence": ...})`. Reviewer resumes with `{"action": "correct", "edits": {"total": 110.0}}` or `{"action": "reject"}`. On correction, it applies `edits`, clears `rule_errors`, and routes back to `revalidate_after_edit` (or directly back to validation!).
7. **`export_json`:** Serializes the reconciled record + `review_status` + `doc_type` to formatted JSON.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START([START]) --> OCR["check_ocr_quality<br/>(Gate vs min_ocr_quality)"]
    OCR -->|"blurry"| HITL["human_review<br/>(interrupt() exception queue)"]
    OCR -->|"readable"| CLS["classify_document<br/>(invoice / contract)"]
    CLS -->|"Send() per page"| P1["extract_page 1"]
    CLS -->|"Send() per page"| P2["extract_page 2"]
    P1 -->|"operator.add"| VAL["merge_and_validate<br/>(Rules + min_confidence)"]
    P2 -->|"operator.add"| VAL
    VAL -->|"passed"| EXP["export_json<br/>(Validated JSON output)"]
    VAL -->|"errors / low conf"| HITL
    HITL -->|"edits supplied"| VAL
    HITL -->|"rejected"| EXP
    EXP --> END([END])
```

**Note on loop safety:** When `human_review` applies edits and routes back to `merge_and_validate`, guard against overwriting human edits with `raw_extractions`! Only merge `raw_extractions` when `extracted` is empty, or overlay `human_edits` last.

## 7. Important APIs, Classes, Methods, and Parameters

| API | Module | Role in This Project |
| :--- | :--- | :--- |
| `StateGraph(IdpState, context_schema=IdpContext)` | `langgraph.graph` | Declares IDP state and configurable quality/confidence thresholds |
| `Send(node, payload)` | `langgraph.types` | Extracts all document pages concurrently |
| `operator.add` | stdlib `operator` | Merges parallel page extractions and audit entries |
| `Command(goto=..., update=...)` | `langgraph.types` | Routes OCR gates, validation failures, and human re-validations |
| `interrupt(payload)` + `Command(resume=...)` | `langgraph.types` | Suspends only exception documents for operator correction |
| `InMemorySaver` | `langgraph.checkpoint.memory` | Persists exception queue state across operator turnaround |

## 8. Syntax & Code Explanations

**Preserving Human Overrides During Re-Validation:**
```python
merged = dict(base_from_pages)
merged.update(state["human_edits"])
```
Overlaying `human_edits` on top of page-extracted defaults ensures re-entering `merge_and_validate` never clobbers an operator's fix!

## 9. Step-by-Step Implementation

1. Define `IdpContext` and `IdpState`.
2. Implement `check_ocr_quality` reading `runtime.context.min_ocr_quality`.
3. Implement `classify_document` and `dispatch_pages` (`Send`).
4. Implement `extract_page` extracting invoice metadata, line items, and totals via regex.
5. Implement `merge_and_validate` checking line-item sums, tax addition, required keys, and `min_confidence`.
6. Implement `human_review` with `interrupt()` returning `Command(goto="merge_and_validate")` on correction or `Command(goto="export_json")` on rejection.
7. Implement `export_json`, compile with `InMemorySaver()`, and test both straight-through processing and HITL discrepancy correction.

## 10. Practical Architecture Code (`langgraph>=1.0.0`)

See [code/01_document_processing_agent.py](./code/01_document_processing_agent.py). It demonstrates multi-page `Send` extraction, accounting rule reconciliation, and human correction followed by automatic re-validation.

## 11. Expected Output

> **Note:** `langgraph` is not preinstalled in this audit environment; output below is **illustrative** of running `code/01_document_processing_agent.py` with `langgraph>=1.0.0`.

```text
[INV-001 Clean] status=auto_approved total=110.0
[INV-002 Discrepant] Interrupted errors=["Math mismatch: subtotal (100.00) + tax (10.00) != total (125.00)"]
[INV-002 Corrected] status=human_corrected total=110.0 rule_errors=[]
All assertions passed.
```

## 12. Real-World Production Deployment Considerations

- **Vision-LLM / OCR Routing:** Send native text PDFs through fast PDF text extraction first; route scanned/skewed images to OCR (Textract/Document AI/Vision LLM) only when text density is low.
- **Cost & Throughput:** Use `IdpContext` thresholds tuned per vendor/tier (strict `0.95` for high-dollar invoices, relaxed for internal receipts).
- **Duplicate Invoice Detection:** Check `(vendor, invoice_no, total)` against a database before ERP export to prevent double-paying vendors.
- **Straight-Through-Processing (STP) Metric:** Track **STP rate** (% auto-approved without human touch) alongside **escape rate** (% of auto-approved docs later flagged wrong by audits).

## 13. Advantages & Limitations

**Advantages:**
- Accounting cross-checks catch silent OCR digit misreads that confidence scores alone miss.
- Re-validating after human edits catches accidental operator typos.
- Parallel page extraction scales cleanly to multi-page documents.

**Limitations:**
- Regex extractors handle semi-structured templates; arbitrary vendor layouts require structured LLM extraction (`with_structured_output`).
- Merging line items across page breaks needs table-continuation heuristics in production PDFs.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Re-running `merge_and_validate` without applying `human_edits` last | Operator's fix gets overwritten with old OCR value | Always overlay `state["human_edits"]` after merging `raw_extractions` |
| Trusting LLM self-reported confidence alone | Wrong totals auto-approved silently | Enforce deterministic mathematical & schema cross-checks |
| Skipping OCR quality check | Wasted extraction cost on blank/blurry scans | Gate low-quality inputs before `Send` extraction |
| Floating-point equality (`subtotal + tax == total`) | False mismatch (`0.1 + 0.2 != 0.3`) | Compare with tolerance `abs(a - b) < 0.01` or use `Decimal` |

## 15. Best Practices

- Use `Decimal` (or integer cents) for real production financial reconciliation.
- Surface bounding-box/page provenance next to every flagged field in the human review UI.
- Continuously feed human corrections back into your eval dataset and few-shot prompt library.

## 16. Comparison with Alternative Designs

| Dimension | Pure OCR Templates | Single-Shot LLM Extract | Hybrid IDP LangGraph |
| :--- | :--- | :--- | :--- |
| Layout flexibility | Low (breaks on new vendors) | High | High |
| Financial correctness | Manual scripts | Weak (silent digit errors) | Strong (rule reconciliation) |
| Exception handling | Ad-hoc CSV queues | None | Native `interrupt()` + re-verify |
| Auditability | Medium | Low | Full state + edit audit trail |

## 17. Key Takeaways

- Never confuse *model confidence* with *business-rule correctness*—always reconcile totals deterministically.
- Always route human edits back through the validator before final export.
- Measure both **STP rate** and **audit escape rate** when tuning confidence thresholds.

## 18. Interview Questions & Answers

**Q1. Why is `abs(subtotal + tax - total) < 0.01` (or `Decimal`) critical even when an extractor reports 0.99 confidence?**
OCR and vision models routinely misread visually similar digits (`0`/`8`, `3`/`8`, `1`/`7`) with very high confidence. Deterministic arithmetic reconciliation catches those silent errors reliably before money leaves the company.

**Q2. What bug happens if `human_review` sends edits back to `merge_and_validate` without special care?**
`merge_and_validate` would re-aggregate the original `raw_extractions` and silently overwrite the reviewer's fix, causing an infinite `merge_and_validate ↔ human_review` loop. Storing overrides in `human_edits` and overlaying them *last* solves it cleanly.

**Q3. Why check `ocr_quality` *before* classification and extraction?**
Blurry, rotated, or blank scans fail extraction anyway; gating them early saves LLM/API costs, avoids noisy hallucinated fields, and sends them straight to human re-upload or higher-DPI OCR.

**Q4. How do you optimize STP rate without increasing financial errors?**
Track field-level error rates per vendor, use strict thresholds + mandatory reconciliation rules on monetary fields, auto-approve only when *both* confidence and rules pass, and sample a small random % (e.g., 2%) of auto-approved docs for ongoing QA audits.

**Q5. How do you prevent duplicate payments across retries or re-uploaded invoice PDFs?**
Compute a composite business key `(normalized_vendor, invoice_number, total_cents)` (plus PDF content hash) and enforce a uniqueness constraint in the downstream export store or ERP adapter.

## 19. Official Documentation & References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API (`Send`, `Command`, `context_schema`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

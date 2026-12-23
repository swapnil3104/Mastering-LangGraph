"""Offline-runnable Document Processing (IDP) Agent using LangGraph >= 1.0.0.

Demonstrates:
- OCR quality gating controlled by immutable ``context_schema`` thresholds.
- Multi-page parallel field extraction via ``Send`` and ``operator.add``.
- Deterministic accounting rule reconciliation (line items + tax == total).
- Human-in-the-loop ``interrupt()`` exception queue with post-edit re-validation.
- Formatted JSON export preserving full audit trail.

No API keys or network access required.
Run:
    pip install "langgraph>=1.0.0"
    python 15-real-world-projects/08-document-processing-agent/code/01_document_processing_agent.py
"""

from __future__ import annotations

import json
import operator
import re
from dataclasses import dataclass
from typing import Annotated, Any, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command, Send, interrupt


@dataclass(frozen=True)
class IdpContext:
    min_ocr_quality: float = 0.70
    min_confidence: float = 0.85


class IdpState(TypedDict):
    doc_id: str
    pages: list[dict[str, Any]]
    doc_type: Literal["invoice", "contract", "unknown"]
    raw_extractions: Annotated[list[dict[str, Any]], operator.add]
    extracted: dict[str, Any]
    avg_confidence: float
    rule_errors: list[str]
    human_edits: dict[str, Any]
    review_status: Literal["auto_approved", "human_corrected", "rejected"]
    exported_json: str
    audit_log: Annotated[list[str], operator.add]


class PageTaskState(TypedDict):
    page: dict[str, Any]


VENDOR_RE = re.compile(r"Vendor:\s*(.+)")
INV_RE = re.compile(r"Invoice\s*#:\s*(\S+)")
ITEM_RE = re.compile(r"Item:\s*.+?\$(\d+(?:\.\d{2})?)")
SUBTOTAL_RE = re.compile(r"Subtotal:\s*\$(\d+(?:\.\d{2})?)")
TAX_RE = re.compile(r"Tax:\s*\$(\d+(?:\.\d{2})?)")
TOTAL_RE = re.compile(r"Total:\s*\$(\d+(?:\.\d{2})?)")


def check_ocr_quality(
    state: IdpState,
    runtime: Runtime[IdpContext],
) -> Command[Literal["classify_document", "human_review"]]:
    if not state["pages"]:
        return Command(
            goto="human_review",
            update={"rule_errors": ["Document has no pages."], "audit_log": ["ocr: empty"]},
        )
    avg_q = sum(float(p["ocr_quality"]) for p in state["pages"]) / len(state["pages"])
    if avg_q < runtime.context.min_ocr_quality:
        return Command(
            goto="human_review",
            update={
                "rule_errors": [f"Low OCR quality ({avg_q:.2f} < {runtime.context.min_ocr_quality:.2f})."],
                "audit_log": [f"ocr: blocked avg_q={avg_q:.2f}"],
            },
        )
    return Command(
        goto="classify_document",
        update={"audit_log": [f"ocr: passed avg_q={avg_q:.2f}"]},
    )


def classify_document(state: IdpState) -> dict[str, Any]:
    text = " ".join(p["text"] for p in state["pages"]).lower()
    if "invoice" in text:
        doc_type: Literal["invoice", "contract", "unknown"] = "invoice"
    elif "agreement" in text or "contract" in text:
        doc_type = "contract"
    else:
        doc_type = "unknown"
    return {"doc_type": doc_type, "audit_log": [f"classify_document: {doc_type}"]}


def dispatch_pages(state: IdpState) -> list[Send] | str:
    if not state["pages"]:
        return "merge_and_validate"
    return [Send("extract_page", {"page": p}) for p in state["pages"]]


def extract_page(state: PageTaskState) -> dict[str, Any]:
    """Extract structured invoice fields and mock confidence from a single page."""
    page = state["page"]
    text = page["text"]
    fields: dict[str, Any] = {"page": page["page"], "confidence": float(page["ocr_quality"])}

    if m := VENDOR_RE.search(text):
        fields["vendor"] = m.group(1).strip()
    if m := INV_RE.search(text):
        fields["invoice_no"] = m.group(1).strip()
    items = [float(x) for x in ITEM_RE.findall(text)]
    if items:
        fields["line_items"] = items
    if m := SUBTOTAL_RE.search(text):
        fields["subtotal"] = float(m.group(1))
    if m := TAX_RE.search(text):
        fields["tax"] = float(m.group(1))
    if m := TOTAL_RE.search(text):
        fields["total"] = float(m.group(1))

    return {
        "raw_extractions": [fields],
        "audit_log": [f"extract_page[{page['page']}]: extracted {len(fields) - 2} field(s)"],
    }


def merge_and_validate(
    state: IdpState,
    runtime: Runtime[IdpContext],
) -> Command[Literal["export_json", "human_review"]]:
    """Merge parallel page extractions, apply human edits LAST, and run accounting checks."""
    merged: dict[str, Any] = {"line_items": []}
    confs: list[float] = []
    for chunk in sorted(state["raw_extractions"], key=lambda c: c["page"]):
        confs.append(float(chunk["confidence"]))
        for k, v in chunk.items():
            if k in {"page", "confidence"}:
                continue
            if k == "line_items":
                merged["line_items"].extend(v)
            else:
                merged[k] = v

    # Overlay human corrections LAST so re-validation never clobbers operator fixes.
    merged.update(state["human_edits"])
    avg_conf = round(sum(confs) / len(confs), 2) if confs else 0.0

    errors: list[str] = []
    for req in ("vendor", "invoice_no", "subtotal", "tax", "total"):
        if req not in merged:
            errors.append(f"Missing required field '{req}'.")

    if "subtotal" in merged and merged["line_items"]:
        item_sum = round(sum(merged["line_items"]), 2)
        if abs(item_sum - float(merged["subtotal"])) >= 0.01:
            errors.append(
                f"Line item mismatch: sum ({item_sum:.2f}) != subtotal ({float(merged['subtotal']):.2f})"
            )

    if all(k in merged for k in ("subtotal", "tax", "total")):
        expected = round(float(merged["subtotal"]) + float(merged["tax"]), 2)
        actual = round(float(merged["total"]), 2)
        if abs(expected - actual) >= 0.01:
            errors.append(
                f"Math mismatch: subtotal ({float(merged['subtotal']):.2f}) + tax ({float(merged['tax']):.2f}) != total ({actual:.2f})"
            )

    if avg_conf < runtime.context.min_confidence and not state["human_edits"]:
        errors.append(f"Low extraction confidence ({avg_conf:.2f} < {runtime.context.min_confidence:.2f}).")

    if errors:
        return Command(
            goto="human_review",
            update={
                "extracted": merged,
                "avg_confidence": avg_conf,
                "rule_errors": errors,
                "audit_log": [f"merge_and_validate: {len(errors)} error(s) -> human_review"],
            },
        )

    status: Literal["auto_approved", "human_corrected"] = (
        "human_corrected" if state["human_edits"] else "auto_approved"
    )
    return Command(
        goto="export_json",
        update={
            "extracted": merged,
            "avg_confidence": avg_conf,
            "rule_errors": [],
            "review_status": status,
            "audit_log": [f"merge_and_validate: passed status={status}"],
        },
    )


def human_review(state: IdpState) -> Command[Literal["merge_and_validate", "export_json"]]:
    """Pause defective/low-confidence documents for operator field corrections."""
    decision = interrupt(
        {
            "doc_id": state["doc_id"],
            "extracted": state["extracted"],
            "rule_errors": state["rule_errors"],
            "avg_confidence": state["avg_confidence"],
        }
    )
    if decision.get("action") == "correct":
        edits = dict(decision.get("edits", {}))
        combined = {**state["human_edits"], **edits}
        return Command(
            goto="merge_and_validate",
            update={
                "human_edits": combined,
                "audit_log": [f"human_review: applied edits={list(edits.keys())} -> re-validate"],
            },
        )
    return Command(
        goto="export_json",
        update={"review_status": "rejected", "audit_log": ["human_review: rejected"]},
    )


def export_json(state: IdpState) -> dict[str, Any]:
    payload = {
        "doc_id": state["doc_id"],
        "doc_type": state["doc_type"],
        "review_status": state["review_status"],
        "avg_confidence": state["avg_confidence"],
        "data": state["extracted"],
        "rule_errors": state["rule_errors"],
    }
    return {
        "exported_json": json.dumps(payload, indent=2),
        "audit_log": [f"export_json: status={state['review_status']}"],
    }


def build_idp_graph() -> Any:
    builder = StateGraph(IdpState, context_schema=IdpContext)
    builder.add_node("check_ocr_quality", check_ocr_quality)
    builder.add_node("classify_document", classify_document)
    builder.add_node("extract_page", extract_page)
    builder.add_node("merge_and_validate", merge_and_validate)
    builder.add_node("human_review", human_review)
    builder.add_node("export_json", export_json)

    builder.add_edge(START, "check_ocr_quality")
    builder.add_conditional_edges("classify_document", dispatch_pages, ["extract_page", "merge_and_validate"])
    builder.add_edge("extract_page", "merge_and_validate")
    builder.add_edge("export_json", END)

    return builder.compile(checkpointer=InMemorySaver())


def make_input(doc_id: str, pages: list[dict[str, Any]]) -> IdpState:
    return {
        "doc_id": doc_id,
        "pages": pages,
        "doc_type": "unknown",
        "raw_extractions": [],
        "extracted": {},
        "avg_confidence": 0.0,
        "rule_errors": [],
        "human_edits": {},
        "review_status": "auto_approved",
        "exported_json": "",
        "audit_log": [],
    }


def main() -> None:
    graph = build_idp_graph()
    ctx = IdpContext(min_ocr_quality=0.70, min_confidence=0.85)

    # S1: Clean two-page invoice passes straight through.
    clean_pages = [
        {"page": 1, "ocr_quality": 0.96, "text": "INVOICE\nVendor: Acme Cloud\nInvoice #: A-101\nItem: Hosting $60.00"},
        {"page": 2, "ocr_quality": 0.94, "text": "Item: Storage $40.00\nSubtotal: $100.00\nTax: $10.00\nTotal: $110.00"},
    ]
    r1 = graph.invoke(make_input("INV-001", clean_pages), config={"configurable": {"thread_id": "idp-1"}}, context=ctx)
    parsed1 = json.loads(r1["exported_json"])
    print(f"[INV-001 Clean] status={parsed1['review_status']} total={parsed1['data']['total']}")
    assert parsed1["review_status"] == "auto_approved" and parsed1["data"]["total"] == 110.0

    # S2: OCR misread total ($125.00 instead of $110.00) triggers HITL and re-validates after fix.
    bad_pages = [
        {"page": 1, "ocr_quality": 0.92, "text": "INVOICE\nVendor: Acme Cloud\nInvoice #: A-102\nItem: Hosting $100.00"},
        {"page": 2, "ocr_quality": 0.91, "text": "Subtotal: $100.00\nTax: $10.00\nTotal: $125.00"},
    ]
    cfg2 = {"configurable": {"thread_id": "idp-2"}}
    paused = graph.invoke(make_input("INV-002", bad_pages), config=cfg2, context=ctx)
    assert "__interrupt__" in paused, "Expected HITL interrupt on math mismatch"
    print(f"[INV-002 Discrepant] Interrupted errors={paused['__interrupt__'][0].value['rule_errors']}")

    r2 = graph.invoke(Command(resume={"action": "correct", "edits": {"total": 110.0}}), config=cfg2, context=ctx)
    parsed2 = json.loads(r2["exported_json"])
    print(f"[INV-002 Corrected] status={parsed2['review_status']} total={parsed2['data']['total']} rule_errors={parsed2['rule_errors']}")
    assert parsed2["review_status"] == "human_corrected"
    assert parsed2["data"]["total"] == 110.0
    assert parsed2["rule_errors"] == []
    print("All assertions passed.")


if __name__ == "__main__":
    main()

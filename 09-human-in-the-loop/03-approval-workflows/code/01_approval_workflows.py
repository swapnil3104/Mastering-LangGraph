"""Offline Approval Workflows example using langgraph>=1.0.0.

Demonstrates:
- Multi-outcome human review: approve, revise, reject, escalate.
- Atomic state update + routing via ``Command(goto=..., update=...)``.
- Bounded revision loop (``max_revisions``) preventing infinite cycles.
- Append-only audit trail using ``Annotated[list[str], operator.add]``.

No API keys or network access required.
"""

from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class DocState(TypedDict):
    """State for a document publication approval workflow."""

    doc_id: str
    title: str
    body: str
    revision_count: int
    max_revisions: int
    feedback: str
    status: str
    audit_log: Annotated[list[str], operator.add]


def draft_document(state: DocState) -> dict:
    """Create or revise the draft purely from title + prior feedback."""
    next_rev = state["revision_count"] + 1
    if state["feedback"]:
        body = f"{state['title']} v{next_rev} (Updated per feedback: {state['feedback']})"
    else:
        body = f"{state['title']} v{next_rev} (Initial draft)"

    return {
        "body": body,
        "revision_count": next_rev,
        "status": "in_review",
        "audit_log": [f"draft v{next_rev} prepared"],
    }


def human_review(
    state: DocState,
) -> Command[
    Literal["draft_document", "publish_document", "reject_document", "escalate_document"]
]:
    """Pause for human decision and route via Command(goto=..., update=...)."""
    allowed = ["approve", "revise", "reject", "escalate"]
    decision = interrupt(
        {
            "doc_id": state["doc_id"],
            "revision": state["revision_count"],
            "max_revisions": state["max_revisions"],
            "body": state["body"],
            "allowed_actions": allowed,
        }
    )

    action = str(decision.get("action", "")).strip().lower()
    reviewer = str(decision.get("reviewer", "unknown"))
    feedback = str(decision.get("feedback", "")).strip()

    if action == "approve":
        return Command(
            goto="publish_document",
            update={
                "status": "approved",
                "feedback": feedback,
                "audit_log": [f"v{state['revision_count']} approved by {reviewer}"],
            },
        )

    if action == "revise":
        if not feedback:
            raise ValueError("Feedback is required when requesting a revision.")
        if state["revision_count"] >= state["max_revisions"]:
            reason = f"Max revisions ({state['max_revisions']}) reached"
            return Command(
                goto="escalate_document",
                update={
                    "status": "escalated",
                    "feedback": reason,
                    "audit_log": [f"auto-escalated by guard: {reason}"],
                },
            )
        return Command(
            goto="draft_document",
            update={
                "status": "needs_revision",
                "feedback": feedback,
                "audit_log": [
                    f"v{state['revision_count']} revision requested by {reviewer}: {feedback}"
                ],
            },
        )

    if action == "reject":
        return Command(
            goto="reject_document",
            update={
                "status": "rejected",
                "feedback": feedback or "Rejected without comment",
                "audit_log": [f"v{state['revision_count']} rejected by {reviewer}"],
            },
        )

    if action == "escalate":
        return Command(
            goto="escalate_document",
            update={
                "status": "escalated",
                "feedback": feedback or "Escalated by reviewer",
                "audit_log": [f"v{state['revision_count']} escalated by {reviewer}"],
            },
        )

    raise ValueError(f"Unsupported review action: {action!r}. Expected one of {allowed}.")


def publish_document(state: DocState) -> dict:
    """Terminal side-effect node executed only after explicit approval."""
    return {
        "status": "published",
        "audit_log": [f"{state['doc_id']} published at v{state['revision_count']}"],
    }


def reject_document(state: DocState) -> dict:
    """Terminal node for rejected documents."""
    return {"status": "rejected", "audit_log": [f"{state['doc_id']} archived as rejected"]}


def escalate_document(state: DocState) -> dict:
    """Terminal node recording escalation for senior review."""
    return {
        "status": "escalated",
        "audit_log": [f"{state['doc_id']} queued for senior review ({state['feedback']})"],
    }


def build_approval_graph():
    """Compile the approval workflow graph."""
    builder = StateGraph(DocState)
    builder.add_node("draft_document", draft_document)
    builder.add_node("human_review", human_review)
    builder.add_node("publish_document", publish_document)
    builder.add_node("reject_document", reject_document)
    builder.add_node("escalate_document", escalate_document)

    builder.add_edge(START, "draft_document")
    builder.add_edge("draft_document", "human_review")
    # Outgoing transitions from human_review are driven by Command(goto=...).
    builder.add_edge("publish_document", END)
    builder.add_edge("reject_document", END)
    builder.add_edge("escalate_document", END)

    return builder.compile(checkpointer=InMemorySaver())


def make_doc(doc_id: str, title: str, max_revisions: int = 2) -> DocState:
    return {
        "doc_id": doc_id,
        "title": title,
        "body": "",
        "revision_count": 0,
        "max_revisions": max_revisions,
        "feedback": "",
        "status": "new",
        "audit_log": [],
    }


if __name__ == "__main__":
    graph = build_approval_graph()

    print("=== Scenario 1: Revise with feedback -> Approve ===")
    cfg1 = {"configurable": {"thread_id": "doc-1"}}
    p1 = graph.invoke(make_doc("DOC-1", "Policy Draft", max_revisions=2), cfg1)
    assert "__interrupt__" in p1
    print(f"Rev 1 paused | allowed={p1['__interrupt__'][0].value['allowed_actions']}")

    p2 = graph.invoke(
        Command(
            resume={
                "action": "revise",
                "reviewer": "editor-lee",
                "feedback": "Mention 30-day return window",
            }
        ),
        cfg1,
    )
    assert "__interrupt__" in p2
    assert p2["revision_count"] == 2
    print(f"Rev 2 paused | body={p2['__interrupt__'][0].value['body']}")

    done1 = graph.invoke(
        Command(resume={"action": "approve", "reviewer": "editor-lee"}), cfg1
    )
    assert done1["status"] == "published"
    assert done1["revision_count"] == 2
    assert "Mention 30-day return window" in done1["body"]
    print(
        f"Final status: {done1['status']} | revisions={done1['revision_count']} | "
        f"audit_entries={len(done1['audit_log'])}"
    )

    print("\n=== Scenario 2: Reject with rationale ===")
    cfg2 = {"configurable": {"thread_id": "doc-2"}}
    graph.invoke(make_doc("DOC-2", "Q4 Spec"), cfg2)
    done2 = graph.invoke(
        Command(
            resume={
                "action": "reject",
                "reviewer": "pm-patel",
                "feedback": "Out of scope for Q4",
            }
        ),
        cfg2,
    )
    assert done2["status"] == "rejected"
    assert done2["feedback"] == "Out of scope for Q4"
    print(f"Final status: {done2['status']} | feedback={done2['feedback']}")

    print("\n=== Scenario 3: Exceed max_revisions -> Auto-escalate ===")
    cfg3 = {"configurable": {"thread_id": "doc-3"}}
    graph.invoke(make_doc("DOC-3", "Legal Notice", max_revisions=2), cfg3)
    graph.invoke(
        Command(
            resume={
                "action": "revise",
                "reviewer": "counsel-kim",
                "feedback": "Clarify jurisdiction",
            }
        ),
        cfg3,
    )
    done3 = graph.invoke(
        Command(
            resume={
                "action": "revise",
                "reviewer": "counsel-kim",
                "feedback": "Still needs changes",
            }
        ),
        cfg3,
    )
    assert done3["status"] == "escalated"
    assert done3["revision_count"] == 2
    print(
        f"Final status: {done3['status']} | revisions={done3['revision_count']} | "
        f"escalated_reason={done3['feedback']}"
    )

    print("\nAll approval workflow assertions passed.")

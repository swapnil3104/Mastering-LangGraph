# Notes — Approval Workflows

> Module: **09 — Human-in-the-Loop** | Subtopic: **03**

---

## 1. Introduction

Production HITL systems rarely boil down to a simple boolean prompt. Editors ask for copy tweaks before approving; compliance officers escalate borderline cases to legal; managers reject proposals with written rationale that becomes part of the audit record. **Approval workflows** model these multi-outcome human decisions as explicit, durable LangGraph state machines that remain easy to inspect, reason about, and bound.

## 2. What Is the Concept?

An **approval workflow** is a stateful graph pattern combining:
1. A **proposal/drafting node** that creates or revises work based on feedback.
2. A **review gate node** calling `interrupt()` with the complete proposal and decision schema.
3. **Multi-way routing** (`approve`, `revise`, `reject`, `escalate`) implemented cleanly with `Command(goto=..., update=...)` or conditional edges.
4. A **bounded retry guard** preventing infinite `draft ↔ review` loops.
5. **Terminal outcome nodes** (`publish`, `archive_rejected`, `escalate_to_director`) ensuring side effects run only along authorized paths.

## 3. Why It Is Important

- **Eliminates Dead Ends:** Reviewers can request targeted revisions instead of forcing a hard restart from scratch.
- **Prevents Infinite Cycles:** Max-revision counters guarantee every stuck draft exits cleanly via rejection or escalation.
- **Creates Defensible Audits:** Every version, comment, actor, and decision is preserved in state and checkpoints.
- **Matches Organizational Hierarchy:** Easy to chain sequential approvals (team lead → legal → VP) or conditional escalations.

## 4. Core Concepts & Terminology

- **`Command(goto="node_name", update={...})`:** Returned from a node to simultaneously update state *and* pick the next node dynamically.
- **Graph Visualization Type Hint:** Annotating `def review_node(...) -> Command[Literal["publish", "draft", "reject", "escalate"]]:` enables LangGraph to render accurate Mermaid/ASCII edges automatically.
- **Bounded Revision Loop:** Comparing `state["revision_count"] >= state["max_revisions"]` before looping back to `draft`.
- **Decision Contract:** A strict schema for the resume payload (e.g., `{"action": "revise", "reviewer": "alice", "feedback": "Tighten intro"}`).
- **Audit Log Reducer:** `audit_log: Annotated[list[str], operator.add]` preserves every event without accidental overwrites.

## 5. How It Works Internally

1. `draft_document` creates version `1` (or incorporates `state["feedback"]` for version `2+`) and increments `revision_count`.
2. `human_review` calls `interrupt(payload)` containing the current `title`, `body`, `revision_count`, `max_revisions`, and allowed actions.
3. On resume via `Command(resume=decision)`:
   - The node replays from line 1, hits `interrupt()`, and receives `decision`.
   - It validates `action` against allowed actions.
   - If `action == "revise"` **and** `revision_count >= max_revisions`, the guard overrides routing and returns `Command(goto="escalate", update=...)` instead of looping forever.
   - Otherwise, it returns `Command(goto=target_node, update=...)`.
4. The Pregel engine commits the `update` dict using each field's reducer and schedules `target_node` for the next super-step.

> **Important:** Notice how `draft_document` and `human_review` are *separate* nodes. When `human_review` routes back to `draft_document`, the next visit to `human_review` is a brand-new node invocation with its own fresh `interrupt()`—so there are zero call-order index conflicts across revisions!

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S([START]) --> D[draft_document]
    D --> R[human_review]
    R --> I{"interrupt(draft + options)"}
    I -.-> H[Human Reviewer]
    H -.->|"approve / revise / reject / escalate"| I
    I -->|approve| P[publish_document]
    I -->|"revise (under cap)"| D
    I -->|"revise (at max_revisions)"| ES[escalate_document]
    I -->|escalate| ES
    I -->|reject| RJ[reject_document]
    P --> E([END])
    ES --> E
    RJ --> E
```

## 7. Important APIs, Classes, Methods & Parameters

| API | Purpose | Key Notes |
| :--- | :--- | :--- |
| `Command(goto=..., update=...)` | Update state and dynamically route to the next node | Must use `Literal[...]` return annotation for static graph rendering |
| `interrupt(payload)` | Pause for reviewer decision | Include draft text, version, allowed actions, and remaining revisions |
| `Command(resume=decision)` | Supply human choice | Pass structured dict: `{"action": ..., "reviewer": ..., "feedback": ...}` |
| `Annotated[list[str], operator.add]` | Append-only audit log | Prevents later nodes from erasing earlier approval entries |
| `InMemorySaver` | Checkpointer for local testing | Swap for `SqliteSaver`/`PostgresSaver` in production |

## 8. Syntax & Code Explanations

```python
from typing import Literal
from langgraph.types import Command, interrupt

def human_review(
    state: DocState,
) -> Command[Literal["publish", "draft", "reject", "escalate"]]:
    decision = interrupt({
        "doc_id": state["doc_id"],
        "revision": state["revision_count"],
        "max_revisions": state["max_revisions"],
        "body": state["body"],
        "allowed_actions": ["approve", "revise", "reject", "escalate"],
    })

    action = decision.get("action")
    reviewer = decision.get("reviewer", "unknown")
    feedback = decision.get("feedback", "")

    if action == "approve":
        return Command(
            goto="publish",
            update={"status": "approved", "audit_log": [f"approved by {reviewer}"]},
        )
    if action == "revise":
        if state["revision_count"] >= state["max_revisions"]:
            return Command(
                goto="escalate",
                update={
                    "status": "escalated",
                    "feedback": f"Revision cap reached: {feedback}",
                    "audit_log": [f"auto-escalated after max revisions ({reviewer})"],
                },
            )
        return Command(
            goto="draft",
            update={"status": "needs_revision", "feedback": feedback},
        )
    if action == "reject":
        return Command(
            goto="reject",
            update={"status": "rejected", "feedback": feedback},
        )
    raise ValueError(f"Unsupported review action: {action!r}")
```

Using `Command` eliminates a separate `route_after_review` helper function because the state update and destination live together atomically.

## 9. Step-by-Step Implementation

1. Define state with `status`, `feedback`, `revision_count`, `max_revisions`, and an append-only `audit_log`.
2. Build `draft_document` to generate/refine content purely from `topic` + `feedback`, incrementing `revision_count`.
3. Build `human_review` returning `Command[Literal[...]]` with clear validation and a max-revision guard.
4. Build terminal nodes (`publish`, `reject`, `escalate`) so side effects run *only* once a final decision is reached.
5. Note: When using `Command(goto=...)`, you do **not** need explicit outgoing `add_edge("human_review", ...)` calls—the `Literal` annotation handles topology documentation.
6. Compile with a checkpointer and test every branch (`approve`, `revise -> approve`, `reject`, and `max_revisions -> escalate`).

## 10. Practical Example

See [code/01_approval_workflows.py](./code/01_approval_workflows.py) for a complete offline document-publication approval pipeline testing:
1. Revise once with feedback → approve on revision 2.
2. Direct reject with recorded rationale.
3. Attempting to revise past `max_revisions=2` → automatic escalation.

## 11. Expected Output

> **Note:** Output below is *illustrative* (`langgraph` is not preinstalled in the audit environment).

```text
=== Scenario 1: Revise with feedback -> Approve ===
Rev 1 paused | allowed=['approve', 'revise', 'reject', 'escalate']
Rev 2 paused | body=Policy Draft v2 (Updated per feedback: Mention 30-day return window)
Final status: published | revisions=2 | audit_entries=5

=== Scenario 2: Reject with rationale ===
Final status: rejected | feedback=Out of scope for Q4

=== Scenario 3: Exceed max_revisions -> Auto-escalate ===
Final status: escalated | revisions=2 | escalated_reason=Max revisions (2) reached

All approval workflow assertions passed.
```

## 12. Real-World Applications

- **Editorial & Marketing Content:** Draft → copy edit → legal review → CMS publish.
- **Pull Request / Policy Changes:** Automated security policy draft reviewed by engineering managers.
- **Contract Drafting:** Clause revision loops between sales ops and counsel with escalation caps.
- **Loan Underwriting:** Analyst approves, asks borrower for missing docs, rejects, or escalates to senior credit committee.

## 13. Advantages & Limitations

### Advantages
- Explicit, auditable decision transitions instead of ad-hoc `if/else` glue.
- Revision caps prevent runaway human-AI ping-pong or LLM token waste.
- Clean separation between drafting and publishing side effects.

### Limitations
- Invalid resume payloads (e.g., typo `"aprove"`) must be validated explicitly—raise a clear error or loop back to `interrupt()` with guidance.
- Multi-reviewer quorum (e.g., "2 of 3 approvers") requires extra state tracking (approved IDs set) and careful concurrency design.
- SLA expiration/reminders must be driven by an external scheduler (cron/queue) inspecting pending threads.

## 14. Common Mistakes & Troubleshooting

1. **Unbounded revision loops:** Forgetting `max_revisions` lets a workflow cycle indefinitely.
2. **Omitting `Command[Literal[...]]` type hints:** Causes `graph.get_graph().draw_mermaid()` to miss dynamic edges.
3. **Mixing `draft` and `interrupt` in one node with loops:** Re-entering the same node via a loop complicates replay—keep `draft` and `review` as distinct nodes.
4. **Overwriting `audit_log`:** Defining `audit_log: list[str]` without `operator.add` loses earlier reviewer actions.
5. **Publishing inside `human_review`:** Mixing the approval gate with the publishing side effect increases risk during refactors; keep `publish` as its own downstream node.

## 15. Best Practices

- Always include `allowed_actions` and `revision_count / max_revisions` inside the `interrupt()` payload so UIs can render disabled buttons accurately.
- Require non-empty `feedback` when `action` is `"revise"` or `"reject"`.
- Normalize/lowercase `action` before matching.
- Log every transition with actor name and version number.
- Make `escalate` a real terminal or secondary-tier node rather than silently dropping the request.

## 16. Comparison with Related Concepts

| Pattern | Conditional Edges | `Command(goto=..., update=...)` |
| :--- | :--- | :--- |
| State update & routing | Separate (node returns dict, router fn reads state) | Combined atomically inside the node |
| Best for | Simple static/shared routing functions | Approval gates where human decision drives next node directly |
| Graph visualization | Automatic from `add_conditional_edges` | Automatic when annotated with `Command[Literal[...]]` |

## 17. Key Takeaways

- Model approval workflows as distinct `draft → review → terminal` nodes with `Command(goto=..., update=...)`.
- Always bound revision loops with `max_revisions` and a deterministic fallback (escalate or reject).
- Use `Annotated[list[str], operator.add]` to preserve a tamper-evident-style sequential audit history inside graph state.

## 18. Interview Questions & Answers

1. **Q: Why combine `Command(goto=..., update=...)` in an approval node instead of writing a separate conditional edge function?**
   **A:** The human's decision directly determines both the state fields to record (`status`, `feedback`, `audit_log`) and the next node to run (`publish`, `draft`, `reject`, `escalate`). `Command` keeps that decision logic in one cohesive place and avoids duplicating string checks in a separate router function.

2. **Q: How do you prevent infinite revision loops in a HITL workflow?**
   **A:** Track `revision_count` and `max_revisions` in state. In the review node, check `revision_count >= max_revisions` whenever `"revise"` is chosen and deterministically route to `"escalate"` or `"reject"` instead of looping back to `"draft"`.

3. **Q: Should `draft_document` and `human_review` be one node or two?**
   **A:** Two separate nodes. Separating them ensures each revision executes cleanly as a new graph super-step, keeps the drafting logic independent of replay, and lets you swap in an LLM drafting node later without risking duplicate LLM calls during review replays.

4. **Q: How would you implement a multi-stage approval chain (e.g., Editor → Legal)?**
   **A:** Either add a second review node (`legal_review`) after `editor_review` approves, or track an `approval_stage` index with a single reusable review node that checks the current stage and advances until all required stages approve.

5. **Q: Why include `allowed_actions` inside the `interrupt()` payload?**
   **A:** It decouples the frontend/UI from backend policy rules. For instance, on the final allowed revision, the payload can omit `"revise"` or flag `can_revise: False` so the reviewer immediately sees that only `"approve"`, `"reject"`, or `"escalate"` remain.

## 19. Official Documentation & References

- [Interrupts Guide](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)

# Notes — Conditional Workflows

> Module: **04 — Workflows & Control Flow** | Subtopic: **02 — Conditional Workflows**

---

## 1. Introduction

A static sequential chain executes every node unconditionally. In production systems, however, the next step almost always depends on *what just happened*: did validation pass, is the expense above an approval threshold, is the document safe to process, or should we terminate early?

**Conditional workflows** introduce branching decisions directly into the graph topology via `add_conditional_edges`. They let you express business rules and guard logic visually and declaratively while keeping individual node functions simple and reusable.

---

## 2. What Is the Concept?

In LangGraph, a conditional edge attaches a **routing function** (also called a condition function or decision edge) to a source node (or `START`):

- After the source node finishes and commits its state update, LangGraph invokes the routing function with the updated state.
- The routing function returns either:
  - A **label/key** mapped to a target node name via `path_map`, or
  - Directly a target node name (or `END`), or
  - A list of target node names (to branch conditionally to multiple nodes in parallel).
- LangGraph schedules the selected target(s) in the next superstep.

Crucially, **a routing function does not update state**—it only reads state and decides *where to go next*. (When you want to update state and jump in the same step, see [08-command-api](../08-command-api/README.md).)

---

## 3. Why It Is Important

- **Early exits save cost and latency:** Invalid, empty, or policy-violating inputs can short-circuit to `END` without invoking expensive downstream LLM or API calls.
- **Explicit business rules:** Thresholds, compliance gates, and fallbacks live in small, inspectable Python functions rather than buried inside giant prompts or nested `if/else` monoliths.
- **Accurate graph visualization:** Supplying `path_map` (or `Literal[...]` return annotations) allows `graph.get_graph().draw_mermaid()` to draw every possible outgoing edge statically.
- **Cleaner testing:** You can unit-test the routing function independently by passing minimal mock state dicts and asserting the returned label.

---

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **`add_conditional_edges`** | Builder method attaching a runtime decision function to a source node (or `START`). |
| **Routing / Condition Function** | Pure callable `(state) -> str \| list[str]` that inspects state and chooses the next edge(s). |
| **`path_map`** | Optional `dict[Hashable, str]` translating logical router outputs (e.g. `"approved"`) to graph node names (e.g. `"auto_approve"` or `END`). |
| **Conditional Entry Point** | Attaching `add_conditional_edges(START, fn, path_map)` to branch immediately based on input. |
| **Guard Gate** | A validation node paired with a conditional edge that rejects malformed inputs early. |
| **Exhaustive Fallback** | A guaranteed default return branch ensuring the router never raises an unexpected key error. |
| **Fan-In Convergence** | Multiple conditional branches leading into one shared finalization node or `END`. |

---

## 5. How It Works Internally

During `builder.compile()`, LangGraph registers the conditional edge definition as a **Branch** attached to the source node:

1. **Source Node Execution (Superstep *k*):** The source node runs and returns a partial state dict. Its updates are applied to the graph's channels *before* the router runs.
2. **Router Evaluation (End of Superstep *k*):** LangGraph invokes `path(state)` passing the freshly updated state snapshot.
3. **Target Resolution:**
   - If `path_map` is provided, LangGraph looks up `path_map[result]` (raising `ValueError` / `KeyError` if `result` is not present in `path_map`).
   - If `path_map` is omitted, `result` itself must match a registered node name or `END`.
4. **Scheduling (Superstep *k + 1*):** The resolved target node(s) are triggered. If the target is `END`, no successor is scheduled for that path.

Note: In LangGraph's runtime, a routing function executes **after** the source node writes its updates, so it always observes the source node's output—not the stale pre-node state.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> V["validate_request"]
    V -->|"invalid"| RJ["reject_request"]
    V -->|"valid"| SC["score_risk"]
    SC -->|"low_risk (<= $500)"| AA["auto_approve"]
    SC -->|"medium_risk ($501–$5000)"| MR["manager_review"]
    SC -->|"high_risk (> $5000)"| RJ
    AA --> N["finalize_decision"]
    MR --> N
    RJ --> N
    N --> E(["END"])
```

Notice the two distinct conditional gates:
- `validate_request` acts as a **guard gate**, short-circuiting invalid inputs directly to `reject_request`.
- `score_risk` acts as a **decision gate**, dispatching valid requests across three risk tiers that all reconverge at `finalize_decision`.

---

## 7. Important APIs, Classes, Methods & Parameters

### `StateGraph.add_conditional_edges`
```python
builder.add_conditional_edges(
    source="score_risk",       # Source node name, or START
    path=route_by_risk,        # Callable taking state -> label (or list of labels)
    path_map={                 # Optional mapping: label -> node name (or END)
        "low": "auto_approve",
        "medium": "manager_review",
        "high": "reject_request",
    },
)
```

### Type Annotations for Static Introspection
When omitting `path_map`, LangGraph inspects `Literal[...]` return annotations to know all valid targets when rendering Mermaid diagrams:

```python
from typing import Literal

def route_by_risk(state: RequestState) -> Literal["auto_approve", "manager_review", "reject_request"]:
    if state["risk_score"] < 30:
        return "auto_approve"
    if state["risk_score"] < 70:
        return "manager_review"
    return "reject_request"
```

Using **both** `Literal[...]` and `path_map` provides the best combination of type checking, decoupling, and accurate visual diagrams.

---

## 8. Syntax & Code Explanations

### Returning Logical Labels with `path_map`
```python
def route_after_validation(state: RequestState) -> Literal["valid", "invalid"]:
    return "valid" if state["is_valid"] else "invalid"

builder.add_conditional_edges(
    "validate_request",
    route_after_validation,
    {
        "valid": "score_risk",
        "invalid": "reject_request",
    },
)
```
Why prefer logical labels (`"valid"`, `"invalid"`) over hardcoding node names? If you later rename `"score_risk"` to `"assess_compliance"`, you only change `path_map` in one place—the router function stays untouched.

### Early Exit Directly to `END`
```python
builder.add_conditional_edges(
    "validate_request",
    lambda s: "continue" if s["is_valid"] else "stop",
    {"continue": "process", "stop": END},
)
```
Early exits are ideal for preflight checks where no rejection message or formatting node is needed.

### Conditional Entry Point from `START`
```python
builder.add_conditional_edges(
    START,
    lambda s: "fast" if s.get("cached") else "full",
    {"fast": "return_cached", "full": "compute_fresh"},
)
```
Attaching a conditional edge to `START` avoids needing a dummy pass-through entry node.

---

## 9. Step-by-Step Implementation

1. **Define state with explicit decision fields:** Store computed flags/scores (`is_valid`, `risk_score`, `error_reason`) in state rather than re-parsing raw input inside every router.
2. **Write nodes that compute facts:** e.g., `validate_request` sets `is_valid` and `reason`; `score_risk` sets `risk_score`.
3. **Write pure router functions:** Read the computed fields and return a `Literal[...]` label. Never perform API calls, logging side effects, or state mutations inside the router.
4. **Attach conditional edges with `path_map`:** Explicitly map every possible label in the `Literal` to a real node name or `END`.
5. **Reconverge branches where appropriate:** Route terminal branch nodes to a shared `finalize_decision` node or directly to `END`.
6. **Test every single branch:** Write assertions covering boundary values (`0`, `-1`, `500`, `500.01`, `5000`, `5000.01`) to catch off-by-one errors.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

See the full runnable offline example in [code/01_conditional_workflows.py](./code/01_conditional_workflows.py). Below is a concise excerpt:

```python
from typing import Literal, TypedDict
from langgraph.graph import START, END, StateGraph


class ExpenseState(TypedDict):
    amount: float
    category: str
    is_valid: bool
    status: str
    reason: str


def validate_expense(state: ExpenseState) -> dict[str, object]:
    if state["amount"] <= 0:
        return {"is_valid": False, "reason": "Amount must be positive"}
    if not state["category"].strip():
        return {"is_valid": False, "reason": "Category is required"}
    return {"is_valid": True, "reason": "Passed validation"}


def route_validation(state: ExpenseState) -> Literal["valid", "invalid"]:
    return "valid" if state["is_valid"] else "invalid"


def route_amount_tier(state: ExpenseState) -> Literal["low", "medium", "high"]:
    if state["amount"] <= 500:
        return "low"
    if state["amount"] <= 5000:
        return "medium"
    return "high"
```

---

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in the audit environment; run `python code/01_conditional_workflows.py` in an environment with `langgraph>=1.0.0` to verify live execution).

```text
=== Conditional Workflow Decisions ===
  [invalid]  amount=-10.0  -> status=REJECTED       | path=['validate_request', 'reject_request', 'finalize']
  [low]      amount=250.0  -> status=AUTO_APPROVED  | path=['validate_request', 'score_risk', 'auto_approve', 'finalize']
  [medium]   amount=1200.0 -> status=NEEDS_MANAGER  | path=['validate_request', 'score_risk', 'manager_review', 'finalize']
  [high]     amount=9500.0 -> status=REJECTED       | path=['validate_request', 'score_risk', 'reject_request', 'finalize']

All assertions passed.
```

---

## 12. Real-World Applications

- **Expense & loan approval pipelines:** Auto-approve low amounts, escalate medium amounts to human review, reject invalid or policy-breaching requests.
- **RAG quality gates:** If retrieved context meets a relevance threshold, answer directly; otherwise broaden the query or abstain.
- **Input safety / guardrail filters:** Block prompt-injection or PII-heavy requests before calling downstream models.
- **Cache-first execution:** Check cache at `START`; branch to `return_cached` on hit or full compute pipeline on miss.
- **Feature-flag / tier-based processing:** Route free vs enterprise customers down different enrichment depths.

---

## 13. Advantages & Limitations

### Advantages
- **Deterministic & auditable:** Every decision rule is inspectable Python code.
- **Clean separation of concerns:** Nodes compute state; routers select transitions; `path_map` binds topology.
- **Cost efficient:** Skips irrelevant nodes automatically via early branching or `END`.
- **Easy static analysis:** `path_map` + `Literal` make valid execution paths obvious in diagrams and code review.

### Limitations
- **State updates cannot happen inside the router:** If you need to both write a reason/label *and* jump atomically, use `Command` ([08-command-api](../08-command-api/README.md)).
- **Static target list:** Every possible target node must exist at compile time (for dynamic fan-out counts, use `Send` in [09-send-api-and-map-reduce](../09-send-api-and-map-reduce/README.md)).
- **Growing complexity:** Large numbers of nested boolean gates can become hard to maintain; consider dedicated routing tables ([03-routing](../03-routing/README.md)) or subgraphs ([07-subgraphs](../07-subgraphs/README.md)).

---

## 14. Common Mistakes & Troubleshooting

1. **Router returning a label missing from `path_map`:**
   - Produces a runtime error when the unhandled value occurs (often on edge cases like `None` or empty string). Always include an explicit `else` fallback branch and unit-test boundary inputs.
2. **Putting side effects or LLM calls inside the router function:**
   - LangGraph treats routers as control-flow predicates, not checkpointed nodes. Side effects inside a router are invisible to `stream_mode="updates"` and may repeat during debugging/replay. Instead, run the LLM/classification inside a **node**, write the label to state, and have a tiny pure router read that key.
3. **Mixing static and conditional edges unintentionally:**
   - Adding **both** `add_edge("a", "b")` and `add_conditional_edges("a", router)` means `"b"` will run unconditionally *in addition to* whatever `router` chooses! Remove the static edge when `"a"` should branch exclusively.
4. **Assuming conditional edges execute before the source node updates state:**
   - They run **after** the source node finishes and merges its partial dict into state.
5. **Forgetting `END` in `path_map`:**
   - If your router returns `"stop"` intended to finish the graph, `"stop": END` must be present in `path_map` (using the imported `END` constant, not the string `"END"`).

---

## 15. Best Practices

- **Compute in nodes, decide in routers:** Write the score/flag/classification inside a node so it is logged, streamed, and checkpointed; keep the router a 3–8 line pure function.
- **Always type router return values with `Literal[...]`** and pair with `path_map`.
- **Use logical outcome names** (`"valid"`, `"invalid"`, `"retry"`, `"fallback"`) rather than coupling routers tightly to downstream node names.
- **Reconverge branches deliberately** into a shared finalizer/audit node when all outcomes share common formatting or telemetry.
- **Boundary-test every threshold:** Explicitly test `<`, `<=`, `==`, empty strings, and `None`.

---

## 16. Comparison with Related Concepts

| Concept | Updates State? | Best Used When |
| :--- | :---: | :--- |
| **Conditional Edge (`add_conditional_edges`)** | No | Keeping state logic (node) and branching policy (router) cleanly separated with clear static diagrams |
| **Multi-Way Routing** | Via classifier node | Dispatching across 3+ specialized handlers based on intent/type (see [03-routing](../03-routing/README.md)) |
| **`Command(update=..., goto=...)`** | Yes | A single node must atomically update state *and* choose the next node (see [08-command-api](../08-command-api/README.md)) |
| **Static Edge (`add_edge`)** | No | The next step is always unconditional |

---

## 17. Key Takeaways

- `add_conditional_edges(source, router_fn, path_map)` introduces runtime branching without sacrificing graph readability.
- Routers must be **pure and deterministic**—perform classification, scoring, or I/O inside a preceding node.
- Pairing `Literal[...]` return types with `path_map` improves type safety, refactoring flexibility, and Mermaid visualization.
- Early exits to `END` save latency and prevent unnecessary downstream computation.
- Never leave a stray static `add_edge` on a source node unless you intentionally want that target to *always* run alongside the conditional choice.

---

## 18. Interview Questions & Answers

**Q1. Can a conditional routing function in LangGraph modify the graph state directly?**  
No. A routing function only reads the state snapshot and returns the next edge key/node name(s). Any state mutations should happen in the preceding node, or inside a node returning `Command(update=..., goto=...)`.

**Q2. Why should you run an LLM classifier inside a node instead of inside the `add_conditional_edges` routing function?**  
Running the LLM inside a node makes its output part of the persisted state, visible in `stream_mode="updates"`, checkpointed for replay/debugging, and decoupled from graph navigation. Putting it inside the router hides its result and risks repeated calls.

**Q3. What happens if you call both `builder.add_edge("check", "default")` and `builder.add_conditional_edges("check", router, {"alt": "other"})`?**  
Both edges remain active: `"default"` will **always** run unconditionally, and `"other"` will *also* run in the same superstep when `router` returns `"alt"`. If you want exclusive branching, remove the static edge and include `"default"` inside `path_map`.

**Q4. What is the advantage of using `path_map` instead of returning node names directly?**  
`path_map` decouples logical business outcomes (e.g., `"approved"`, `"needs_review"`) from physical node names, guarantees complete static visibility for diagram rendering, and prevents arbitrary string typos from silently routing to unintended targets.

**Q5. How do you route straight from graph input without creating a dummy start node?**  
Use a conditional entry point: `builder.add_conditional_edges(START, entry_router, path_map)`.

**Q6. What happens if a conditional router returns a string that is not in `path_map`?**  
LangGraph raises a runtime error (`KeyError`/`ValueError` during branch target resolution). Always write exhaustive `if/elif/else` logic with a safe default/fallback label.

---

## 19. Official Documentation & References

- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

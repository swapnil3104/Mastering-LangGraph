# Notes — Branching and Merging

> Module: **04 — Workflows & Control Flow** | Subtopic: **05 — Branching and Merging**

---

## 1. Introduction

Simple parallel fan-out is easy when every branch has the exact same length (1 hop each) and runs unconditionally. Real production graphs are messier:

- One branch takes **1 step** (fast cache/lookup), while another takes **2 steps** (fetch → enrich).
- A conditional router activates **only a subset** of branches (e.g., always run inventory check; run fraud review only if high value; run customs check only if international).
- A final merge node must run **exactly once**, after *whichever* branches were actually triggered have finished.

This is the core challenge of **branching and merging**, and understanding how LangGraph handles **synchronization**, **uneven branch depths**, and **`defer=True`** eliminates one of the most notorious classes of graph bugs.

---

## 2. What Is the Concept?

Branching and merging covers three interconnected mechanics:

1. **Conditional Multi-Branch Fan-Out:** A conditional edge returning a `list[str]` of target nodes—activating 1, 2, or *k* branches dynamically from a fixed graph topology.
2. **Multi-Predecessor Fan-In (`add_edge(["a", "b"], "merge")`):** Declaring a join barrier that waits for **all** listed nodes (`a` and `b`) to complete in the same cycle before firing `merge`.
3. **Deferred Execution (`add_node("merge", fn, defer=True)`):** Instructing LangGraph to delay running `merge` until **no other active tasks remain** in the graph's execution wave—making asymmetric, optional, and uneven-depth merges run **exactly once**!

---

## 3. Why It Is Important

- **Prevents double-firing merge nodes:** A naive graph with uneven branches (`fast -> merge` and `slow1 -> slow2 -> merge`) can accidentally invoke `merge` **twice**—once when `fast` finishes, and again when `slow2` finishes!
- **Prevents deadlocks on conditional branches:** If you use `add_edge(["always_branch", "optional_branch"], "merge")`, what happens when `optional_branch` wasn't taken? A strict wait-for-all barrier can skip `merge` completely! `defer=True` solves this elegantly.
- **Avoids wasted duplicate downstream work:** If `merge` triggers an LLM call or database write, firing it twice doubles cost and creates duplicate side effects.

---

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **Diamond Topology** | `A -> B, C -> D`: splits at `A` and reconverges at `D`. |
| **Uneven Branch Depth** | One branch takes 1 superstep (`A -> fast -> merge`) while a sibling takes 2+ (`A -> slow1 -> slow2 -> merge`). |
| **Conditional Multi-Fan-Out** | A conditional edge function returning `list[str]` to run a chosen subset of branches concurrently. |
| **Eager Join** | Separate `add_edge("fast", "merge")` + `add_edge("slow2", "merge")` calls; `merge` triggers whenever *either* incoming edge fires. |
| **Barrier Join (`add_edge([u, v], "merge")`)** | `merge` waits until **every** listed node has run in the current cycle. |
| **Deferred Node (`defer=True`)** | `merge` is held back until all other scheduled upstream tasks finish, firing **once** even with optional or uneven-depth branches. |
| **Partial-Result Synthesizer** | A merge node designed to gracefully combine whichever optional branch keys are present in state. |

---

## 5. How It Works Internally

Compare what happens under the hood for the three join styles when `START` fans out to `fast` (1 step) and `slow1 -> slow2` (2 steps):

### Case 1: Separate Static Edges (`add_edge("fast", "merge")`, `add_edge("slow2", "merge")`)
- **Superstep 1:** `fast` and `slow1` run. `fast` triggers `merge`; `slow1` triggers `slow2`.
- **Superstep 2:** **Both `merge` AND `slow2` run!** `merge` sees only `fast`'s data (stale/incomplete!). `slow2` triggers `merge` again.
- **Superstep 3:** **`merge` runs a SECOND time** with both results. (Bug!)

### Case 2: Multi-Predecessor List Edge (`add_edge(["fast", "slow2"], "merge")`)
- **Superstep 1:** `fast` and `slow1` run. `fast` records arrival at barrier; `slow1` triggers `slow2`.
- **Superstep 2:** `slow2` runs and completes the barrier.
- **Superstep 3:** `merge` runs **exactly once** with both results!
- *Caveat:* If `slow1` is **optional** (conditionally skipped), the barrier never sees `slow2` complete, so `merge` will not trigger at all!

### Case 3: Deferred Node (`add_node("merge", merge_fn, defer=True)`)
- Regardless of whether `slow1 -> slow2` ran, took 1 hop, took 4 hops, or was skipped by a conditional edge:
- LangGraph holds `merge` pending until all non-deferred active nodes finish.
- **Final Superstep:** `merge` runs **exactly once** with the complete merged state from whichever branches actually executed!

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> INTAKE["intake_order"]
    INTAKE -->|"always"| INV["check_inventory<br/>(1 hop)"]
    INTAKE -->|"if amount > 500"| FR1["screen_fraud<br/>(hop 1)"]
    FR1 --> FR2["enrich_risk_profile<br/>(hop 2)"]
    INTAKE -->|"if international"| CUS["calculate_customs<br/>(1 hop)"]

    INV --> M["merge_decision<br/>(defer=True)"]
    FR2 --> M
    CUS --> M
    M --> E(["END"])
```

Look how clean this is:
- Domestic small order (`$100`, US): runs `intake_order -> check_inventory -> merge_decision` (1 branch, 1 hop).
- International large order (`$1200`, DE): runs `check_inventory` (1 hop), `calculate_customs` (1 hop), AND `screen_fraud -> enrich_risk_profile` (2 hops). Because `merge_decision` has `defer=True`, it waits until `enrich_risk_profile` finishes in the next superstep and runs **exactly once**.

---

## 7. Important APIs, Classes, Methods & Parameters

### `defer=True` on `add_node` (LangGraph `>=1.0.0`)
```python
builder.add_node("merge_decision", merge_decision, defer=True)
```

### Conditional Multi-Branch Fan-Out
```python
def select_checks(state: OrderState) -> list[str]:
    targets = ["check_inventory"]  # always required
    if state["amount"] > 500:
        targets.append("screen_fraud")
    if state["country"] != "US":
        targets.append("calculate_customs")
    return targets

builder.add_conditional_edges(
    "intake_order",
    select_checks,
    ["check_inventory", "screen_fraud", "calculate_customs"],
)
```
Note: Passing a **list** of valid destination node names (or a `dict` `path_map`) as the third argument to `add_conditional_edges` tells LangGraph all possible outgoing targets for static graph validation and Mermaid rendering.

### List Fan-In Edge (When ALL Listed Branches Always Execute)
```python
builder.add_edge(["check_a", "check_b"], "merge_all")
```

---

## 8. Syntax & Code Explanations

### Returning Optional Branch Keys Safely
Because conditional branches may or may not execute, `merge_decision` should read branch results defensively (e.g., checking membership in `state["branch_outputs"]`):

```python
def merge_decision(state: OrderState) -> dict[str, object]:
    outputs = state["branch_outputs"]  # dict merged via reducer
    notes = sorted(f"{k}={v}" for k, v in outputs.items())
    # If fraud ran, honor its flag; otherwise default to False.
    blocked = outputs.get("fraud_blocked", False) or not outputs.get("in_stock", True)
    return {
        "approved": not blocked,
        "summary": "; ".join(notes),
        "trace": ["merge_decision"],
    }
```

### Pairing `defer=True` with Single Static Edges
When using `defer=True` on `merge_decision`, connect each terminal branch node directly:
```python
builder.add_edge("check_inventory", "merge_decision")
builder.add_edge("enrich_risk_profile", "merge_decision")
builder.add_edge("calculate_customs", "merge_decision")
```
Wait—why *single* static edges here instead of `add_edge([...], ...)`?
Because with `defer=True`, `merge_decision` is triggered if *at least one* incoming edge schedules it, **and** waits until all other active work in the graph finishes before executing once.

---

## 9. Step-by-Step Implementation

1. **Map out every branch's path length and optionality:** Identify which branches always run vs conditionally run, and which take 1 hop vs multiple hops.
2. **Choose the right join strategy:**
   - All branches unconditional & 1 hop → `add_edge(["a", "b"], "merge")`.
   - All branches unconditional & uneven depths → `add_edge(["a", "b_end"], "merge")` OR `defer=True`.
   - Optional/conditional branches with or without uneven depths → **`defer=True`** on `merge`.
3. **Define reducers for shared outputs** (`branch_outputs` dict reducer, `notes` list reducer, `trace` list reducer).
4. **Implement conditional fan-out** returning `list[str]` and pass the allowed targets list as the 3rd arg to `add_conditional_edges`.
5. **Test every combination of active branches** and assert `result["trace"].count("merge_decision") == 1`!

---

## 10. Practical Examples (`langgraph>=1.0.0`)

See the full runnable offline example in [code/01_branching_and_merging.py](./code/01_branching_and_merging.py). It processes domestic small, domestic large (uneven 2-hop fraud path), and international large (3 branches of mixed lengths) orders, verifying `merge_decision` fires **exactly once** in every case.

---

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in the audit environment; run `python code/01_branching_and_merging.py` with `langgraph>=1.0.0` to observe live output).

```text
=== Branching & Merging (defer=True) Results ===
  [domestic_small] approved=True  merge_runs=1 | checks=['inventory']
  [domestic_large] approved=True  merge_runs=1 | checks=['fraud_enriched', 'inventory']
  [intl_large]     approved=False merge_runs=1 | checks=['customs', 'fraud_enriched', 'inventory']

All assertions passed.
```

---

## 12. Real-World Applications

- **Order fulfillment & risk orchestration:** Always check stock; optionally run 2-step fraud enrichment and international customs checks; make one final fulfillment decision.
- **Multi-source RAG with optional web search:** Always query internal vector DB; conditionally run multi-step web search → scrape → summarize when internal confidence is low; synthesize once.
- **Code review pipelines:** Always run fast linter; conditionally run multi-step security scan and dependency audit; post one consolidated PR comment.
- **Healthcare/insurance claim triage:** Branch asymmetrically into specialized review sub-pipelines depending on claim attributes, merging into one adjudication node.

---

## 13. Advantages & Limitations

### Advantages
- **Exact-once merge execution** even with uneven branch depths and optional paths.
- **No duplicate side effects** (emails, LLM summaries, DB writes) from premature joins.
- **Flexible dynamic combinations:** A small number of conditional branches covers $2^k$ workflow configurations cleanly.
- **Clear graph structure** when paired with `add_conditional_edges(..., targets_list)` and `defer=True`.

### Limitations
- **Slightly trickier mental model:** Readers unfamiliar with `defer=True` may wonder why `merge` waits for a 2-hop branch. Document it clearly with a comment.
- **Must tolerate missing keys:** Because some branches may not execute, `merge` cannot assume every branch key exists.
- **Not a replacement for cycles or arbitrary runtime worker counts:** Combine with `Send` (Topic 09) when the branch count depends on list length.

---

## 14. Common Mistakes & Troubleshooting

1. **Using separate `add_edge` lines without `defer=True` on uneven branches:**
   - `fast -> merge` fires `merge` in superstep 2 while `slow1 -> slow2` is still running, and `slow2 -> merge` fires `merge` *again* in superstep 3. Always assert `trace.count("merge") == 1` in tests!
2. **Using `add_edge(["always", "optional"], "merge")` when `"optional"` might be skipped:**
   - The barrier expects *both* nodes to complete. If `"optional"` is never scheduled, `merge` never fires. Use `defer=True` instead.
3. **Forgetting to pass the list/dict of possible targets in `add_conditional_edges`:**
   - Without `path_map` (or target list), `draw_mermaid()` cannot display the conditional fan-out edges accurately.
4. **Assuming conditional multi-fan-out always returns non-empty list:**
   - If a router accidentally returns `[]`, execution stops immediately at that node without scheduling `merge`. Ensure at least one branch or fallback target (e.g., `["merge_decision"]`) is always returned.
5. **Forgetting reducers on shared state keys written by parallel branches:**
   - Even with conditional fan-out, two active branches writing the same plain key will trigger `InvalidUpdateError`.

---

## 15. Best Practices

- **Assert `trace.count("merge") == 1`** across every branch combination in your unit tests.
- **Use `defer=True` whenever merging optional or uneven-depth branches.**
- **Reserve `add_edge([a, b], "merge")`** for unconditional, guaranteed-to-run parallel joins.
- **Return `["merge"]` (bypass) if zero optional branches apply** so the finalizer still produces a valid response envelope.
- **Sort branch output keys deterministically** inside `merge` so summaries and logs stay reproducible.

---

## 16. Comparison with Related Concepts

| Join Strategy | Uneven Branch Depths | Optional Branches | Merge Runs |
| :--- | :---: | :---: | :--- |
| Separate `add_edge("a", "m")`, `add_edge("b", "m")` | Fires twice (bug) | Works if at least 1 runs | 1 to *k* times |
| List fan-in `add_edge(["a", "b"], "m")` | Waits properly | **Skipped if any missing** | 1 time (only when all run) |
| **`add_node("m", fn, defer=True)`** | **Waits properly** | **Works reliably** | **Exactly 1 time** |

---

## 17. Key Takeaways

- Branching and merging combines conditional fan-out (`list[str]`) with synchronization barriers.
- Separate static edges into a merge node can fire **multiple times** when branches have unequal lengths.
- `add_edge(["a", "b"], "merge")` solves uneven depths **only** when both `a` and `b` are guaranteed to execute.
- `add_node("merge", fn, defer=True)` guarantees **exact-once** merging across both uneven depths and optional conditional branches.
- Always write tests asserting merge execution count across all active branch subsets.

---

## 18. Interview Questions & Answers

**Q1. What happens when a fast 1-hop branch and a slow 2-hop branch both connect via separate `add_edge` calls to the same `merge` node?**  
Without synchronization, `merge` fires twice: first in the superstep right after the 1-hop branch finishes (missing the 2-hop branch's result!), and a second time after the 2-hop branch completes.

**Q2. How does `add_edge(["a", "b_end"], "merge")` differ from `defer=True`?**  
`add_edge(["a", "b_end"], "merge")` is a strict barrier that waits for *both* `a` and `b_end` to run—if a conditional edge skips `b_end`, `merge` will never fire. `defer=True` schedules `merge` to run *once* after all pending non-deferred nodes complete, making it safe for optional conditional branches and uneven depths alike.

**Q3. How can a single conditional edge trigger multiple nodes in parallel?**  
Have the routing function return a `list[str]` of target node names (e.g., `["check_inventory", "screen_fraud"]`), and pass the full list of possible target node names (or a `path_map`) as the third argument to `add_conditional_edges`.

**Q4. What should a merge node do when reading state produced by optional branches?**  
Read keys defensively (using `.get(...)` with safe defaults) because any optional branch that wasn't scheduled will not have written its output.

**Q5. How do you guard against accidentally returning an empty list `[]` from a multi-branch conditional router?**  
Guarantee a default target (such as a required check node or directly `"merge_decision"`) whenever no optional condition matches, so the workflow never terminates silently without running its finalizer.

---

## 19. Official Documentation & References

- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

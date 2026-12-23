# Notes — Entry and End Points

## 1. Introduction

Explicit boundaries make graphs easy to reason about, validate, and debug. In early graph libraries, entry and exit points were hidden in special builder flags that broke down as soon as you needed parallel startup tasks or conditional routing on the very first step. LangGraph unifies graph boundaries with two first-class virtual sentinels: **`START`** and **`END`**.

## 2. What is the Concept

- **`START`** (`"__start__"`): The virtual entry vertex that receives the caller's input dictionary (matching `input_schema` or `state_schema`) and passes it into the first scheduled node(s). It has no computation of its own and cannot be the *target* of an edge.
- **`END`** (`"__end__"`): The virtual terminal vertex representing completion of a branch. When all active branches finish (or route to `END`), Pregel stops executing and returns the output snapshot (projected to `output_schema` if specified).

Because `START` and `END` behave like vertices in `add_edge` and `add_conditional_edges`, you can express:
- A single entry node (`add_edge(START, "check_user")`).
- **Multiple parallel entry nodes** (`add_edge(START, "node_a")`, `add_edge(START, "node_b")`).
- **Conditional entry routing** (`add_conditional_edges(START, router, {...})`).
- **Multiple exit paths** (`add_edge("serve", END)`, `add_edge("deny", END)`).
- **Direct early termination** (`router` returning `END` directly without passing through a dummy node).

## 3. Why It Is Important

- **Uniform mental model:** Entry and exit transitions use the exact same API as every internal transition.
- **Fast early exit:** Unauthorized, invalid, or cached requests short-circuit straight to `END` without wasting LLM tokens or downstream API calls.
- **Cleaner validation:** `builder.compile()` fails fast if no path leaves `START`.
- **Transparent diagrams:** `draw_mermaid()` clearly displays `__start__` and `__end__` nodes with distinct styling (`classDef first`, `classDef last`).

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`START`** | Virtual sentinel (`"__start__"`) receiving initial input state at super-step 0. |
| **`END`** | Virtual sentinel (`"__end__"`) terminating a branch; cannot have outgoing edges. |
| **Entry Point** | First node(s) reachable from `START`. |
| **Parallel Entry** | Multiple outgoing edges from `START`, launching several nodes in super-step 1. |
| **Conditional Entry** | `add_conditional_edges(START, router, path_map)` selecting the initial node dynamically from input state. |
| **Early Termination** | Routing directly to `END` when a guard/validation check rejects or resolves a request early. |
| **Implicit Termination** | A branch reaching a node with no outgoing edges (dead end); Pregel stops that branch when no further triggers exist. |
| **Legacy Aliases** | `builder.set_entry_point("a")` and `builder.set_finish_point("z")` — shorthand equivalents for `add_edge(START, "a")` and `add_edge("z", END)`. |

## 5. How It Works Internally

Under the hood, `langgraph.constants` defines `START = "__start__"` and `END = "__end__"`:

1. **Input Channel Seeding (`START`):**
   - Before super-step 1, Pregel writes the caller's initial input dict to the state channels (applying defaults/reducers).
   - It then activates the internal `START` trigger channel(s).
   - In **Plan** of super-step 1, every node connected from `START` (statically or via conditional entry router) is scheduled together.
2. **Conditional Entry Routing:**
   - When `add_conditional_edges(START, router, path_map)` is compiled, Pregel evaluates `router(initial_state)` right after seeding input channels, firing only the chosen target branch channel(s)—meaning skipped nodes never run.
3. **Branch Termination (`END`):**
   - Edges pointing to `END` do **not** terminate *other* still-active parallel branches! They simply stop writing new trigger channels on *that* branch.
   - Global execution ends only when the **Plan** phase finds **zero** active nodes left across the entire graph (and no pending deferred nodes).
4. **Output Projection:**
   - Upon termination, Pregel reads the final state channels, projects them onto `output_schema` (if provided), and returns the result.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    START(("START")) --> check_user["check_user<br/>(verify allowlist)"]
    check_user -->|"is_authorized == True"| serve["serve<br/>(200 OK)"]
    check_user -->|"is_authorized == False"| deny["deny<br/>(403 Forbidden)"]
    serve --> END(("END"))
    deny --> END
```

**Execution trace for `01_entry_end_points.py`:**

| Input `user` | Super-Step 1 | Router Decision | Super-Step 2 | Final `status` |
| :--- | :--- | :--- | :--- | :--- |
| `"alice"` | `check_user` → `is_authorized=True` | `"serve"` | `serve` → `END` | `"200 OK — welcome alice"` |
| `"mallory"` | `check_user` → `is_authorized=False` | `"deny"` | `deny` → `END` | `"403 Forbidden — mallory"` |

## 7. Important APIs, Classes, Methods & Parameters

### Sentinel Imports

```python
from langgraph.graph import START, END
```

*(Internally equivalent to `START == "__start__"` and `END == "__end__"`. Always import the constants rather than hardcoding magic strings.)*

### Boundary Wiring Methods

| Pattern | Current Recommended API (`>=1.0.0`) | Legacy Equivalent |
| :--- | :--- | :--- |
| Single entry | `builder.add_edge(START, "first")` | `builder.set_entry_point("first")` |
| Parallel entry | `builder.add_edge(START, "a"); builder.add_edge(START, "b")` | *(Not supported by `set_entry_point`)* |
| Conditional entry | `builder.add_conditional_edges(START, router, {...})` | `builder.set_conditional_entry_point(router, {...})` |
| Single exit | `builder.add_edge("last", END)` | `builder.set_finish_point("last")` |
| Multiple exits | `builder.add_edge("serve", END); builder.add_edge("deny", END)` | Multiple `set_finish_point(...)` calls |
| Dynamic exit from node | `return Command(update={...}, goto=END)` | Conditional edge returning `END` |

## 8. Syntax & Code Explanations

In [code/01_entry_end_points.py](./code/01_entry_end_points.py):

```python
def route_after_check(state: AuthState) -> Literal["serve", "deny"]:
    return "serve" if state["is_authorized"] else "deny"

builder.add_edge(START, "check_user")
builder.add_conditional_edges(
    "check_user",
    route_after_check,
    {"serve": "serve", "deny": "deny"},
)
builder.add_edge("serve", END)
builder.add_edge("deny", END)
```

Notice two clean habits here:
1. The router's return type annotation `Literal["serve", "deny"]` documents the valid branch keys and helps LangGraph's visualization/type checks.
2. Passing the explicit `path_map` dict `{"serve": "serve", "deny": "deny"}` guarantees `draw_mermaid()` renders *both* conditional branches explicitly. (If a branch can terminate immediately, you can include `END: END` in the mapping.)

## 9. Step-by-Step Implementation

1. Import `START`, `END`, and `StateGraph` from `langgraph.graph`.
2. Add your guard/entry node(s) and terminal handler node(s).
3. Wire `START` using `add_edge(START, "entry")` (or `add_conditional_edges(START, ...)` for dynamic entry).
4. Add conditional routing for branches that can either continue or exit early.
5. Explicitly connect **every** terminal node to `END` so diagrams and code reviews clearly distinguish intentional stops from forgotten edges.
6. Test *every* entry and exit path individually with `.invoke()`.

## 10. Practical Examples

### Example A — Conditional Entry Directly from `START`

```python
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class CacheState(TypedDict):
    query: str
    cache_hit: bool
    answer: str


def choose_entry(state: CacheState) -> Literal["serve_cached", "compute"]:
    return "serve_cached" if state["cache_hit"] else "compute"


def serve_cached(state: CacheState) -> dict[str, str]:
    return {"answer": f"[CACHE] Result for '{state['query']}'"}


def compute(state: CacheState) -> dict[str, str]:
    return {"answer": f"[FRESH] Computed answer for '{state['query']}'"}


builder = StateGraph(CacheState)
builder.add_node("serve_cached", serve_cached)
builder.add_node("compute", compute)

builder.add_conditional_edges(
    START,
    choose_entry,
    {"serve_cached": "serve_cached", "compute": "compute"},
)
builder.add_edge("serve_cached", END)
builder.add_edge("compute", END)

app = builder.compile()
print(app.invoke({"query": "langgraph", "cache_hit": True, "answer": ""}))
print(app.invoke({"query": "langgraph", "cache_hit": False, "answer": ""}))
```

### Example B — Parallel Startup + Early Exit via `END`

```python
import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class RequestState(TypedDict):
    user: str
    logs: Annotated[list[str], operator.add]
    response: str


def audit_log(state: RequestState) -> dict[str, list[str]]:
    return {"logs": [f"entry:{state['user']}"]}


def handle_user(state: RequestState) -> dict[str, str]:
    if state["user"] == "guest":
        return {"response": "Read-only access"}
    return {"response": f"Full access for {state['user']}"}


builder = StateGraph(RequestState)
builder.add_node("audit_log", audit_log)
builder.add_node("handle_user", handle_user)

# Both nodes launch concurrently in super-step 1.
builder.add_edge(START, "audit_log")
builder.add_edge(START, "handle_user")

builder.add_edge("audit_log", END)
builder.add_edge("handle_user", END)

app = builder.compile()
print(app.invoke({"user": "alice", "logs": [], "response": ""}))
```

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in the static audit environment where these notes were authored. The outputs below accurately illustrate what you will see when running with `langgraph>=1.0.0`.

**`code/01_entry_end_points.py`:**
```text
{'user': 'alice', 'is_authorized': True, 'status': '200 OK — welcome alice'}
{'user': 'mallory', 'is_authorized': False, 'status': '403 Forbidden — mallory'}
```

**Example A (conditional entry from `START`):**
```text
{'query': 'langgraph', 'cache_hit': True, 'answer': "[CACHE] Result for 'langgraph'"}
{'query': 'langgraph', 'cache_hit': False, 'answer': "[FRESH] Computed answer for 'langgraph'"}
```

**Example B (parallel startup):**
```text
{'user': 'alice', 'logs': ['entry:alice'], 'response': 'Full access for alice'}
```

## 12. Real-World Applications

- **Auth / Guardrail Gateways:** Reject unauthorized or unsafe prompts in node 1 and jump straight to `END` without invoking downstream LLMs.
- **Semantic Cache Fast-Path:** Route directly from `START` to `return_cached` on a cache hit, bypassing retrieval and generation entirely.
- **Parallel Initialization:** Launch session logging, user profile fetching, and guardrail scanning simultaneously from `START` to shave latency off turn 1.
- **Multi-Outcome Workflows:** Route customer tickets cleanly to distinct terminal nodes (`resolved`, `escalated`, `spam_dropped`), each wired explicitly to `END`.

## 13. Advantages & Limitations

### Advantages
- Explicit, self-documenting entry and exit points.
- Supports single, parallel, and conditional entry with one consistent API.
- Enables clean short-circuiting to `END` for cost/latency savings.

### Limitations
- `START` cannot receive incoming edges; `END` cannot have outgoing edges.
- Relying on implicit dead ends (forgetting `add_edge("last", END)`) compiles without error in many cases, which can hide accidental dangling nodes during reviews.

## 14. Common Mistakes & Troubleshooting

| Symptom / Error | Root Cause | Fix |
| :--- | :--- | :--- |
| `ValueError: Graph must have an entrypoint` | Forgot `add_edge(START, ...)` or `add_conditional_edges(START, ...)` | Connect `START` to at least one node before `compile()`. |
| `ValueError: ...` referencing `"__start__"` or `"__end__"` | Hardcoded string typo or wrong edge direction (e.g., `add_edge(END, "a")`) | Always import `START`/`END` from `langgraph.graph` and ensure `START` is source, `END` is target. |
| Mixing `set_entry_point` and `add_edge(START, ...)` redundantly | Copying mixed legacy/modern snippets | Standardize on `add_edge(START, ...)` and `add_edge(..., END)`. |
| Expecting `add_edge("branch_a", END)` to cancel parallel `branch_b` | Misunderstanding Pregel completion semantics | `END` ends only that branch; `branch_b` still finishes before the graph terminates. |
| Unreachable node missing from diagram execution | Registered with `add_node` but no path from `START` | Trace from `START` using `draw_mermaid()` and wire the missing edge. |

## 15. Best Practices

- Always use explicit `START` and `END` edges instead of legacy `set_entry_point` / `set_finish_point`.
- Always import `START` and `END` from `langgraph.graph`—never hardcode `"__start__"` or `"__end__"`.
- Connect every intentional terminal node explicitly to `END` so missing edges stand out during code review.
- Annotate conditional entry/exit router functions with `Literal[...]` (including `END` when applicable) and pass an explicit `path_map`.
- For guardrails or fast-path caches, consider routing directly from `START` to avoid executing unnecessary setup nodes.

## 16. Comparison with Related Concepts

| Aspect | `add_edge(START, ...)` / `add_edge(..., END)` | `set_entry_point` / `set_finish_point` | `Command(goto=END)` |
| :--- | :--- | :--- | :--- |
| **Status in v1.0** | Recommended standard | Legacy shorthand alias | Current (for dynamic routing inside nodes) |
| **Multiple Parallel Entries** | Yes | No (overwrites/single intent) | N/A (inside node) |
| **Conditional Entry** | Yes (`add_conditional_edges(START, ...)`) | Requires separate `set_conditional_entry_point` | N/A |
| **State Update + Stop** | Separate node + edge | Separate node + helper | Combined atomically in one return value |
| **Static Diagram Clarity** | Always visible | Visible | Needs `destinations=(...)` hint on `add_node` |

## 17. Key Takeaways

- `START` and `END` are virtual boundary sentinels imported from `langgraph.graph`.
- Prefer `add_edge(START, ...)` and `add_edge(..., END)` over legacy `set_entry_point` / `set_finish_point` helpers.
- `START` supports single, parallel, and conditional entry patterns uniformly.
- Routing one branch to `END` stops *that branch*—global execution ends only when no active nodes remain.
- Early termination saves LLM cost and latency by short-circuiting invalid or cached requests.

## 18. Interview Questions & Answers

**Q1: Why does LangGraph recommend `add_edge(START, "node")` over `set_entry_point("node")`?**
> **A:** Both produce the same internal edge for a single linear entrypoint, but `add_edge(START, ...)` is more general and consistent: it uses the exact same API as internal edges and naturally extends to multiple parallel entry nodes and conditional entry routing (`add_conditional_edges(START, ...)`).

**Q2: If branch A routes to `END` at super-step 2 while branch B still has work in super-step 3, does the graph terminate early?**
> **A:** No. Routing to `END` simply terminates branch A (it schedules no further downstream nodes). In Pregel, global execution completes only when the **Plan** phase finds zero active nodes left across *all* branches (and no deferred tasks pending).

**Q3: How can you implement a fast-path cache check before running an expensive retrieval node?**
> **A:** Use `builder.add_conditional_edges(START, route_from_start, {"cache_hit": "return_cached", "miss": "retrieve"})`. That way, cache hits jump directly to `return_cached -> END` without executing retrieval or generation.

**Q4: Can you have multiple nodes connected directly to `START` or directly to `END`?**
> **A:** Yes to both. Multiple edges leaving `START` launch those nodes **concurrently in super-step 1** (remember reducers if they write to shared keys). Multiple edges entering `END` simply define multiple valid terminal outcomes.

**Q5: What happens if a node has no outgoing edge to another node or `END`?**
> **A:** That branch stops implicitly once the node finishes (it creates no downstream trigger). However, relying on implicit termination makes it hard to tell intentional exits from forgotten wiring, so explicitly connecting terminal nodes to `END` is best practice.

**Q6: How do you return both a final error message and stop the graph immediately from inside a node?**
> **A:** Return `Command(update={"status": "403 Forbidden"}, goto=END)` (from `langgraph.types`), and declare `destinations=(..., END)` on `add_node` so `draw_mermaid()` still renders the exit edge accurately.

## 19. Official Documentation & References

- [START and END Nodes](https://docs.langchain.com/oss/python/langgraph/graph-api#start-node)
- [Graph API Guide](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Thinking in LangGraph](https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

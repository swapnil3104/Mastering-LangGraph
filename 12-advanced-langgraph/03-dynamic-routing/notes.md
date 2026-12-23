# Notes — Dynamic Routing

> Module: **12 — Advanced LangGraph** | Subtopic: **03 — Dynamic Routing**

---

## 1. Introduction

Real-world agentic workflows rarely follow a fixed pipeline known at compile time. A support router must inspect a ticket, update triage metadata, and immediately hand off to billing, technical support, or escalation. A document analyzer must split an unknown number of sections at runtime and process every section in parallel. LangGraph provides two first-class dynamic routing primitives in `langgraph.types`—**`Command`** and **`Send`**—so control flow responds directly to runtime data while remaining inside the deterministic Pregel engine.

## 2. What Is the Concept

- **`Command`**: A control-flow object returned directly from a node that combines a **state update** (`update`), the **next node(s) to execute** (`goto`), an optional **target graph scope** (`graph=Command.PARENT`), and resume payloads for interrupts (`resume`).
- **`Send`**: A message-like task dispatch object returned from a conditional edge function (or inside `Command.goto`) that invokes a target node with a **custom, per-task input payload** rather than the full shared graph state—enabling true dynamic **map-reduce** fan-out when the number of branches is only known at runtime.

## 3. Why It Is Important

- **Atomic Update + Navigation:** With `add_conditional_edges`, a node writes routing metadata into state and a *second* router function reads it back to pick the next node. `Command` collapses both into one atomic return value.
- **Dynamic Fan-Out Without Static Edges:** Static `add_edge` cannot express "spawn one worker per item in `state['chunks']`." `Send` creates exact task counts on demand in a single superstep.
- **Clean Multi-Agent & Subgraph Handoffs:** Subgraphs can transfer control straight back to a sibling node in the parent graph using `Command.PARENT`, avoiding brittle flag-checking edges in the parent.
- **Reduced State Pollution:** With `Send`, worker nodes receive only the slice they need rather than duplicating temporary routing keys in global state.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`Command`** | Return object combining `update`, `goto`, `graph`, and `resume` instructions. |
| **`goto`** | Node name, `END`, `Send`, or sequence of node names/`Send` objects to schedule next. |
| **`Command.PARENT`** | Sentinel passed to `graph=` letting a subgraph node route and update its immediate parent graph. |
| **`Send(node, arg)`** | Dispatches `node` with custom state payload `arg` in the next superstep. |
| **Map-Reduce Pattern** | Planning phase emits `list[Send]`, worker nodes run in parallel (map), and a downstream node aggregates reduced results (reduce). |
| **Destination Type Hint** | `Command[Literal["billing", "tech", "__end__"]]` annotation enabling `get_graph().draw_mermaid()` to draw dynamic edges. |
| **Dynamic Edge** | A transition decided at runtime rather than statically declared with `add_edge`. |

## 5. How It Works Internally

1. **Returning `Command` from a Node:** During the Pregel **Update Phase** at the superstep barrier, the engine detects that the node returned a `Command` instance instead of a plain `dict`. It extracts `command.update` and applies those writes to the channel reducers, then pushes `command.goto` targets into the next superstep's task queue.
2. **Returning `list[Send]` from a Conditional Edge (or `Command.goto`):** The runtime queues one independent task per `Send(node_name, payload)`. Each worker task receives `payload` instead of the parent's full state snapshot. During the next barrier, all worker return dicts are merged into the **parent graph's** channels using their configured reducers.
3. **Subgraph-to-Parent Routing (`Command.PARENT`):** When a subgraph node returns `Command(update=..., goto="parent_node", graph=Command.PARENT)`, LangGraph bubbles the command up across the subgraph namespace boundary to the parent `Pregel` loop. If a reducer key exists on the parent state, both the parent state update and parent `goto` take effect cleanly at the parent barrier.
4. **Static Analysis for Drawing:** Because `Command` targets live inside Python code, LangGraph inspects `Literal[...]` type parameters on the node's return annotation (`def router(...) -> Command[Literal["a", "b"]]:`)—or an explicit `destinations=("a", "b")` argument in `add_node`—to render edges in `get_graph()`.

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    START_IN(["START"]) --> TRIAGE["triage_node\nreturns Command(update=..., goto=...)"]
    TRIAGE -- "Command goto='billing'" --> BILL["billing_node"]
    TRIAGE -- "Command goto='splitter'" --> SPLIT["split_items"]
    SPLIT -- "[Send('worker', item_1), Send('worker', item_2), ...]" --> W1["worker(item_1)"]
    SPLIT --> W2["worker(item_2)"]
    SPLIT --> WN["worker(item_n)"]
    W1 --> AGG["aggregate_results\n(reads reduced list)"]
    W2 --> AGG
    WN --> AGG
    BILL --> SUB["escalation_subgraph"]
    SUB -- "Command(graph=PARENT, goto='audit')" --> AUDIT["audit_node"]
    AGG --> END_OUT(["END"])
    AUDIT --> END_OUT
```

## 7. Important APIs, Classes, Methods & Parameters

- **`from langgraph.types import Command, Send`**
- **`Command(*, graph=None, update=None, resume=None, goto=())`**:
  - `update: dict[str, Any] | list[tuple[str, Any]] | None` — state delta applied before transitioning.
  - `goto: str | Send | Sequence[str | Send]` — next node(s) or `Send` dispatches.
  - `graph: str | None` — `None` (current graph) or `Command.PARENT` (parent graph).
  - `resume: Any` — value delivered back to a paused `interrupt(...)` call.
- **`Send(node: str, arg: Any)`**:
  - `node` — registered target node name in the current graph.
  - `arg` — payload passed as the worker node's `state` argument.
- **`builder.add_node(name, fn, destinations=("node_a", "node_b"))`**: Explicitly declares valid `Command` targets when return annotations aren't used (e.g., for lambdas or dynamic helpers).
- **`builder.add_conditional_edges(source, path_fn)`**: Supports returning a node name, a list of node names, or `list[Send]`.

## 8. Syntax & Code Explanations

```python
from typing import Annotated, Literal, TypedDict
import operator
from langgraph.types import Command, Send
from langgraph.graph import StateGraph, START, END

class TicketState(TypedDict):
    text: str
    category: str
    results: Annotated[list[str], operator.add]

def triage(state: TicketState) -> Command[Literal["billing", "fanout", "__end__"]]:
    if "invoice" in state["text"].lower():
        # Update state AND route atomically in one return value
        return Command(update={"category": "billing"}, goto="billing")
    if "items:" in state["text"].lower():
        return Command(update={"category": "batch"}, goto="fanout")
    return Command(update={"category": "closed"}, goto=END)

def dispatch_items(state: TicketState) -> list[Send]:
    raw = state["text"].split("items:", 1)[1]
    items = [item.strip() for item in raw.split(",") if item.strip()]
    # Each Send spawns an isolated worker task with a custom dict payload
    return [Send("process_item", {"item": item}) for item in items]
```

- Notice `Command[Literal["billing", "fanout", "__end__"]]`: the `Literal` lets LangGraph validate and visualize outgoing edges without redundant `add_conditional_edges`.
- In `dispatch_items`, returning `list[Send]` schedules `len(items)` parallel invocations of `process_item` in the *same* superstep. When they return `{"results": [processed]}`, the `operator.add` reducer merges every result safely.

## 9. Step-by-Step Implementation

1. Define parent state with **reducers** (`Annotated[list[T], operator.add]` or custom merge reducers) for every key written by parallel `Send` workers or multiple `Command` branches.
2. Define a focused worker input schema (e.g., `class WorkerInput(TypedDict): item: str`) when using `Send`.
3. Write routing nodes returning `Command[Literal[...]]` when updating state and choosing the next node together.
4. Write a conditional-edge mapper (or a `Command(goto=[Send(...)])` node) returning `list[Send]` for variable-length fan-out; handle the empty-list edge case explicitly.
5. For subgraph-to-parent handoffs, define the parent reducer keys, return `Command(update=..., goto="parent_target", graph=Command.PARENT)` from the subgraph node, and wire the subgraph as a normal node in the parent.
6. Verify graph visualization (`get_graph().draw_mermaid()`) and assert outputs across all branches.

## 10. Practical Examples

See the complete offline runnable script at [`code/01_dynamic_routing.py`](./code/01_dynamic_routing.py), which demonstrates:

1. Atomic triage routing with **`Command(update=..., goto=...)`** and `Literal` return hints.
2. Dynamic **map-reduce** fan-out with **`Send`** and safe barrier aggregation via `operator.add`.
3. Subgraph escalation returning **`Command(..., graph=Command.PARENT)`** directly to a parent audit node.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== 1. Command Triage Routing ===
Billing result: category=billing | trail=['triage->billing', 'billing_handled']
Batch result:   category=batch | processed=['ITEM:alpha', 'ITEM:beta', 'ITEM:gamma']

=== 2. Subgraph -> Parent Command.PARENT Routing ===
Escalation result: escalated=True | trail=['parent_entry', 'sub_escalate', 'parent_audit']
All dynamic routing assertions passed.
```

## 12. Real-World Applications

- **Multi-Agent Supervisor Networks:** A supervisor returns `Command(goto=chosen_specialist, update={"active_agent": chosen_specialist})`, and specialists return `Command(goto="supervisor")` upon completion.
- **Document & Research Map-Reduce:** Split a 100-page PDF or search query into dynamic subtasks with `Send`, summarize each in parallel, and reduce into one synthesis report.
- **Hierarchical Support Escalation:** Tier-1 subgraphs resolve routine requests internally or jump directly to a parent `compliance_review` node with `Command.PARENT`.
- **Dynamic Tool/Retriever Selection:** Route queries to zero, one, or multiple retrieval pipelines simultaneously based on query classification.

## 13. Advantages & Limitations

**Advantages**
- Eliminates redundant state keys previously needed only to pass routing flags to conditional edges.
- Scales naturally to dynamic branching factors (`0..N`) without changing graph topology.
- Simplifies subgraph composition via `Command.PARENT`.

**Limitations**
- Untyped `Command` returns hide edges from `get_graph()` visualizations unless annotated with `Literal[...]` or `destinations=...`.
- Combining `Command` with static `add_edge` on the same node can trigger **both** the static edge and `Command.goto`, causing unintended extra executions.
- Returning an empty `Send` list ends that branch silently if you don't route explicitly to a fallback or `END`.

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Adding both `add_edge("a", "b")` and returning `Command(goto="c")` from `"a"` | Both `"b"` and `"c"` execute in the next superstep | Remove the static `add_edge` from nodes that control navigation with `Command`. |
| Omitting `Literal[...]` on `Command` return type | Missing edges in Mermaid / Studio graph diagrams | Annotate `-> Command[Literal["x", "y", "__end__"]]` or pass `destinations=`. |
| `Send` worker writes to a `LastValue` key | `InvalidUpdateError: Can receive only one value per step` | Attach a reducer (`Annotated[list[T], operator.add]`) to the aggregated parent key. |
| Returning `Command.PARENT` with a node name missing in parent | `ValueError` / unknown node error at runtime | Ensure `goto` matches a registered node name in the immediate parent graph. |
| Returning `[]` from a `Send` mapper without guarding | Downstream reduce node never runs | If the list is empty, return `"fallback_node"` or `END` instead of `[]`. |

## 15. Best Practices

- **Use `add_conditional_edges`** when routing is pure read-only branching without mutating state (keeps topology declarative and decoupled from node logic).
- **Use `Command`** when a node must *both* update state and decide its successor, or when jumping to `Command.PARENT`.
- **Use `Send`** whenever branch cardinality is unknown at compile time or workers should only receive a compact payload.
- **Always add `Literal` destination annotations** so static checks and graph visualizations stay accurate.
- **Bound fan-out counts** (e.g., cap items or combine with `max_concurrency`) to protect downstream APIs.

## 16. Comparison with Related Concepts

| Mechanism | Mutates State? | Dynamic Fan-Out (`N` copies)? | Custom Worker Payload? | Parent Graph Jump? |
| :--- | :---: | :---: | :---: | :---: |
| `add_edge` | No | No | No | No |
| `add_conditional_edges` | No | Static list only | No (unless returning `Send`) | No |
| `Command` | **Yes** | Via `goto=[Send(...)]` | Via `Send` | **Yes (`Command.PARENT`)** |
| `Send` | No (worker writes merge via reducer) | **Yes** | **Yes** | No |

## 17. Key Takeaways

1. `Command(update=..., goto=...)` merges state mutation and routing into one atomic node return.
2. `Send(node, payload)` enables true variable-length map-reduce fan-out in a single superstep.
3. Parallel `Send` workers **must** write into reducer-backed parent channels to avoid `InvalidUpdateError`.
4. `Command(..., graph=Command.PARENT)` lets subgraphs hand control directly back to their parent graph.
5. Annotate `Command[Literal[...]]` (or pass `destinations=`) so graph topology remains observable.

## 18. Interview Questions & Answers

1. **Q: When should you prefer `Command` over `add_conditional_edges`?**
   **A:** Prefer `Command` when the node needs to *both* update state and select the next node atomically (common in agent handoffs), or when a subgraph must jump to a parent node via `Command.PARENT`. Prefer `add_conditional_edges` when routing logic should stay decoupled from node execution and requires no state update.

2. **Q: How does `Send` differ from returning a list of node names from a conditional edge?**
   **A:** Returning node names fans out across *different* nodes that all read the same global state snapshot. Returning `list[Send]` can invoke the *same* target node `N` times with distinct custom payloads (`arg`), making it ideal for runtime-sized map-reduce jobs.

3. **Q: What happens if a node has a static `add_edge("a", "b")` AND returns `Command(goto="c")`?**
   **A:** Both edges are active: `"b"` is triggered by the static edge and `"c"` is queued by `Command.goto`, so both run in the next superstep. Nodes that dynamically route with `Command` should not also have unconditional outgoing static edges unless parallel execution is intentional.

4. **Q: Why must `Send` workers return updates to reducer-annotated keys?**
   **A:** Because all `Send` tasks execute in the same superstep and commit their outputs together at the barrier. Writing to an unreduced `LastValue` key from multiple workers raises `InvalidUpdateError`.

5. **Q: How do you preserve Mermaid visualization accuracy when using `Command`?**
   **A:** Declare the return type annotation using `Literal` (e.g., `-> Command[Literal["node_a", "node_b", "__end__"]]`) or pass `destinations=("node_a", "node_b")` to `builder.add_node(...)`.

## 19. Official Documentation & References

- [Use Graph API — Command & Send](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

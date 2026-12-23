# Notes — Command API

> Module: **04 — Workflows & Control Flow** | Subtopic: **08 — Command API**

---

## 1. Introduction

When building graphs with `add_conditional_edges`, a node computes and returns state updates, and then a *separate* routing function inspects that updated state to decide where to go next. For clear, reusable pipelines that separation is ideal.

However, in **dynamic multi-agent handoffs**, **self-routing tool/validation nodes**, and **subgraph-to-parent escalations**, separating the update from the jump forces you to store throwaway routing flags (`next_agent: str`) in state just to relay a decision to a boilerplate router. LangGraph's **`Command` API** solves this by letting a node atomically **update state and dictate the next node(s)** in one return statement.

---

## 2. What Is the Concept?

`Command` (imported from `langgraph.types`) is a control-flow object returned directly from a node function:

```python
from langgraph.types import Command

return Command(
    update={"status": "ESCALATED", "reason": "High severity"},
    goto="human_review",
)
```

With `Command`:
- **`update`** applies a partial dictionary update to state (respecting reducers just like a normal dict return).
- **`goto`** names the next node (or `END`), a **list of nodes** for parallel execution, or a **list of `Send` objects** for dynamic map-reduce.
- **`graph`** optionally targets `Command.PARENT` when returning from inside a child subgraph to jump to a node in the parent graph.
- **`resume`** (used with human-in-the-loop `interrupt()`) passes a user-supplied value when resuming a paused graph.

---

## 3. Why It Is Important

- **Eliminates throwaway routing keys:** No need to pollute state with `next_step` fields whose sole purpose is feeding a 2-line router.
- **Atomic update + navigation:** State mutations and handoff decisions stay co-located inside the node that computed them.
- **Seamless multi-agent handoffs:** Specialist agent A can update context and hand control straight to specialist agent B (or `END`) without routing back through a central hub.
- **Native subgraph escape hatch:** `Command.PARENT` allows a deeply nested child node to escalate directly to a parent graph node cleanly.
- **Dynamic fan-out compatibility:** `goto` can accept a list of node names or `Send` instances for runtime parallelism.

---

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **`Command`** | Control-flow return type from `langgraph.types` combining state updates and graph navigation. |
| **`update`** | Optional dict (or list of tuples) merged into the target graph's state channels via reducers. |
| **`goto`** | Destination node name, `END`, sequence of node names, or `Send` / sequence of `Send` objects. |
| **`Command[Literal[...]]`** | Generic return-type hint declaring all reachable `goto` targets for static analysis and Mermaid rendering. |
| **`Command.PARENT`** | Constant passed to `graph=Command.PARENT` so a subgraph node updates and routes inside its parent graph. |
| **Static Edge Interaction** | Static `add_edge` edges leaving the same node **still execute** alongside `Command(goto=...)`. |
| **Handoff** | Pattern where one agent/node transfers control and context directly to another specialist node. |

---

## 5. How It Works Internally

When a node returns a `Command` object at the end of Superstep *k*:

1. **Scope check (`graph`):**
   - If `graph` is `None` (default), updates and `goto` target the **current graph**.
   - If `graph == Command.PARENT`, execution bubbles out of the current subgraph and targets the **nearest parent graph**.
2. **State update (`update`):** The partial dict is written to the target graph's channels through normal reducer semantics.
3. **Transition scheduling (`goto`):**
   - Target node name (or `END`) is enqueued for Superstep *k + 1*.
   - A list of node names enqueues all listed nodes in parallel for Superstep *k + 1*.
   - *Important:* Any static `add_edge("this_node", "other")` configured on the builder **also** fires! So nodes powered by `Command` typically have **no outgoing static edges**.
4. **Visualization introspection:** During `get_graph().draw_mermaid()`, LangGraph reads the `Command[Literal["a", "b"]]` return annotation to draw outgoing dashed edges statically—even though there are zero `add_conditional_edges` calls!

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> T["triage_node<br/>(returns Command)"]
    T -->|"Command(goto='billing_agent')"| B["billing_agent<br/>(can hand off or END)"]
    T -->|"Command(goto='tech_subgraph')"| TS

    subgraph TS["Child Subgraph: tech_subgraph"]
        DIAG["diagnose_issue"]
    end

    B -->|"re-route if wrong queue"| TS
    TS -->|"Command(goto='escalation', graph=Command.PARENT)"| ESC["escalation"]
    TS -->|"normal finish"| FIN["finalize"]
    B -->|"resolved"| FIN
    ESC --> FIN
    FIN --> E(["END"])
```

Look how naturally `Command` supports:
- `triage_node` routing without a separate router function.
- `billing_agent` handing off to `tech_subgraph` if it spots a technical root cause.
- `diagnose_issue` inside `tech_subgraph` jumping directly out to `escalation` in the parent via `graph=Command.PARENT`.

---

## 7. Important APIs, Classes, Methods & Parameters

### `Command` Signature (Key Fields)
```python
from typing import Literal
from langgraph.graph import END
from langgraph.types import Command

def triage(
    state: CaseState,
) -> Command[Literal["billing_agent", "tech_subgraph", "escalation"]]:
    if state["severity"] == "critical":
        return Command(
            update={"status": "ESCALATED", "trace": ["triage->escalation"]},
            goto="escalation",
        )
    if "invoice" in state["message"].lower():
        return Command(
            update={"status": "IN_BILLING", "trace": ["triage->billing"]},
            goto="billing_agent",
        )
    return Command(
        update={"status": "IN_TECH", "trace": ["triage->tech"]},
        goto="tech_subgraph",
    )
```

### Subgraph-to-Parent Handoff
```python
def diagnose_issue(state: CaseState) -> Command[Literal["escalation", END]]:
    if state["needs_escalation"]:
        return Command(
            update={"status": "PARENT_ESCALATED", "trace": ["diagnose->PARENT:escalation"]},
            goto="escalation",
            graph=Command.PARENT,
        )
    return Command(
        update={"resolution": "Resolved automatically", "status": "RESOLVED", "trace": ["diagnose->END"]},
        goto=END,
    )
```
*(Wait—recall the reducer double-append note from Topic 07! In our runnable example, we use a non-duplicated parent field or carefully separate child vs parent keys so `trace` stays clean.)*

---

## 8. Syntax & Code Explanations

### `Command` vs Dict Return: Remember Static Edges Still Run!
If you wire:
```python
builder.add_edge("triage", "default_next")   # <-- DANGER if triage uses Command!
```
and `triage` returns `Command(goto="billing_agent")`, then **BOTH** `default_next` AND `billing_agent` will execute in the next superstep!
When a node controls its own transitions via `Command`, do **not** attach outgoing `add_edge` calls from it (only incoming edges leading *into* it).

### Why `Command[Literal[...]]` Matters
Without the generic annotation:
- The graph still *runs*,
- **BUT** `draw_mermaid()` and static tooling cannot tell which edges leave that node!
Always annotate:
```python
def my_node(state: MyState) -> Command[Literal["target_a", "target_b", "__end__"]]:
    ...
```
(Using `Literal["target_a", "target_b"]` or including `END` as appropriate—in Python typing, `Literal[END]` works in runtime LangGraph annotations because `END == "__end__"`.)

---

## 9. Step-by-Step Implementation

1. **Import `Command`** from `langgraph.types`.
2. **Identify nodes that decide their own next step** (triage, self-correcting agents, handoff specialists, escalating child nodes).
3. **Annotate each such node's return type** with `Command[Literal[...]]` listing every reachable target.
4. **Return `Command(update={...}, goto=...)`** (adding `graph=Command.PARENT` when targeting the parent graph from a subgraph).
5. **Do NOT add conflicting outgoing `add_edge` edges** from `Command`-routing nodes (unless you deliberately want parallel unconditional execution).
6. **Guard against ping-pong handoff loops:** Include a `handoff_count` / `max_handoffs` counter so Agent A ↔ Agent B can never bounce forever!

---

## 10. Practical Examples (`langgraph>=1.0.0`)

See the full runnable offline example in [code/01_command_api.py](./code/01_command_api.py). It demonstrates:
- `triage_node` routing directly with `Command(update=..., goto=...)`.
- `billing_agent` handling simple billing issues *or* handing off mid-flight to `tech_subgraph` when it detects an API/billing-webhook bug.
- `diagnose_issue` inside `tech_subgraph` resolving normal issues or escalating straight to the parent graph's `escalation_node` via `graph=Command.PARENT`.
- Bounded `hops` counter preventing A ↔ B loops.

---

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in the audit environment; run `python code/01_command_api.py` with `langgraph>=1.0.0` to observe live output).

```text
=== Command API Routing & Subgraph Handoffs ===
  [billing_ok]     status=RESOLVED         hops=2 | handler=billing_agent
  [billing_to_tec] status=RESOLVED         hops=3 | handler=tech_subgraph
  [child_escalate] status=ESCALATED        hops=3 | handler=escalation_node
  [critical_jump]  status=ESCALATED        hops=2 | handler=escalation_node

All assertions passed.
```

---

## 12. Real-World Applications

- **Multi-agent customer support handoffs:** Billing agent discovers a technical issue and hands off cleanly to Engineering agent with context attached.
- **Triage & supervisor nodes:** Dynamically select 1 or multiple specialist agents in a single call.
- **Subgraph escalation:** A nested tool/validation subgraph hits a compliance blocker and jumps straight to the parent's `human_review` node via `Command.PARENT`.
- **Self-routing retry/fallback nodes:** A node updates `retry_count` and loops back to itself or jumps to `fallback` atomically.
- **Human-in-the-loop resume:** Passing `Command(resume=user_decision)` to resume graphs paused by `interrupt()`.

---

## 13. Advantages & Limitations

### Advantages
- **Fewer boilerplate router functions** and fewer throwaway `next_node` fields in state.
- **Atomic update + transition:** Impossible for state update and routing decision to drift out of sync.
- **Only way to jump straight from a subgraph node into a parent node (`Command.PARENT`).**
- **Supports dynamic parallel targets** (`goto=["a", "b"]` or `goto=[Send(...)]`).

### Limitations
- **Tighter coupling:** Nodes now know the names of their downstream neighbors, reducing reuse compared to pure nodes + external `add_conditional_edges`.
- **Hidden control flow without annotations:** Forgetting `Command[Literal[...]]` hides edges from Mermaid visualization.
- **Risk of handoff ping-pong loops:** Decentralized agent-to-agent handoffs must enforce a max-hop counter and `recursion_limit`.

---

## 14. Common Mistakes & Troubleshooting

1. **Leaving a stray static `add_edge` on a `Command` node:**
   - Remember: `Command(goto=...)` is **additive** to static edges! Both the static target and the `goto` target will execute. Remove static outgoing edges from `Command`-controlled nodes.
2. **Forgetting `graph=Command.PARENT` inside a subgraph:**
   - Without `graph=Command.PARENT`, LangGraph searches for the `goto` node inside the **child** subgraph and raises an error or routes locally.
3. **Omitting `Command[Literal[...]]` return annotation:**
   - Breaks visual edge discovery in `draw_mermaid()`. Always list every possible target in `Literal[...]`.
4. **Unbounded agent handoff loops (A → B → A → B):**
   - Always include a `hops` counter in state and force termination/escalation once `hops >= max_hops`.
5. **Passing `Command(update=...)` keys missing from the target (parent) schema:**
   - Keys not defined in `ParentState` are ignored when using `graph=Command.PARENT`. Verify key alignment between child and parent schemas.

---

## 15. Best Practices

- **Use `Command` when a node genuinely owns both the update and next hop** (handoffs, subgraph escalation, self-routing retries).
- **Use `add_conditional_edges` when you want reusable, topology-agnostic nodes** whose transitions are configured externally in the graph builder.
- **Always add `Command[Literal[...]]` type annotations** for accurate graphs and static type checking.
- **Cap peer-to-peer handoffs with `max_hops`** plus `recursion_limit`.
- **Do not mix `add_conditional_edges` and `Command` on the same node** unless you have a very deliberate reason and test both paths.

---

## 16. Comparison with Related Concepts

| Feature | `add_conditional_edges` | `Command(update=..., goto=...)` | `Send(node, payload)` |
| :--- | :---: | :---: | :---: |
| Updates state? | No | **Yes** | Passes private payload (no parent update directly) |
| Decouples node from graph? | **Yes** | No (node names targets) | No (router/node names worker) |
| Jumps to parent subgraph? | No | **Yes (`Command.PARENT`)** | No |
| Spawns *N* copies of same node? | No | Only via `goto=[Send(...)]` | **Yes (primary purpose)** |
| Mermaid edge discovery | Via `path_map` / `Literal` | Via `Command[Literal[...]]` | Via target node annotation |

---

## 17. Key Takeaways

- `Command(update=..., goto=...)` combines state updates and dynamic navigation into one atomic return value.
- Always annotate returning nodes with `Command[Literal[...]]` so LangGraph visualizes edges correctly.
- Static `add_edge` edges leaving a `Command` node **still fire**—remove them when routing exclusively via `Command`.
- Use `graph=Command.PARENT` to escalate straight from a child subgraph node to a parent graph node.
- Always bound handoff cycles with `max_hops` and `recursion_limit`.

---

## 18. Interview Questions & Answers

**Q1. When should you prefer `Command` over `add_conditional_edges`?**  
Prefer `Command` when you need to update state and decide the next node atomically (e.g., agent handoffs without throwaway `next_agent` state keys), or when escaping from a child subgraph back to a parent node (`graph=Command.PARENT`). Prefer `add_conditional_edges` when you want maximum node reusability and centralized graph wiring.

**Q2. What happens if a node returns `Command(goto="node_b")` AND the graph also defines `builder.add_edge("node_a", "node_c")`?**  
Both `node_b` and `node_c` run in the next superstep. `Command.goto` does not cancel outgoing static edges—you should omit static outgoing edges on nodes that route via `Command`.

**Q3. Why should a `Command`-returning node include `Command[Literal["b", "c"]]` in its Python return type hint?**  
LangGraph inspects the `Literal[...]` annotation at graph compilation/visualization time to discover reachable destinations for `get_graph().draw_mermaid()`, keeping diagrams accurate even without `add_conditional_edges`.

**Q4. How does `Command.PARENT` work inside a nested subgraph?**  
Setting `graph=Command.PARENT` tells LangGraph to exit the current subgraph, apply `update` to the parent graph's state channels (respecting parent reducers), and schedule `goto` inside the parent graph.

**Q5. Can `Command` trigger parallel execution of multiple nodes?**  
Yes. Pass a list of node names (`goto=["node_a", "node_b"]`) or a list of `Send` objects (`goto=[Send("worker", x) for x in items]`).

**Q6. What risk increases when multiple nodes hand off directly to one another via `Command`?**  
Decentralized ping-pong loops (e.g., Agent A bounces to Agent B which bounces back to A). Mitigate with an explicit `hops` / `max_hops` counter in state alongside `recursion_limit`.

---

## 19. Official Documentation & References

- [Use the Graph API (`Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Using Subgraphs (`Command.PARENT`)](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

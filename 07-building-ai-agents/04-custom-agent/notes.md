# Notes — Custom Agent

> Module: **07 — Building AI Agents** | Lesson: **04**

---

## 1. Introduction

Every non-trivial agent eventually hits a requirement that does not fit neatly into a generic chat loop: redacting sensitive input before the first LLM call, injecting tenant policy from a database, routing blocked requests straight to a refusal node, emitting a validated Pydantic object alongside the chat message, or logging node-level metrics into state. This lesson teaches how to design **custom agents** cleanly using LangGraph 1.x's `StateGraph` and `Command` primitives — and when `langchain.agents.create_agent` middleware is already enough.

---

## 2. What Is the Concept?

A **custom agent** is an agent built explicitly with `StateGraph` where you own:
1. **The State Schema:** Extending `MessagesState` with structured domain fields (user metadata, citations, retry counts, structured answer, execution trace).
2. **The Node Topology:** Inserting custom nodes *before*, *inside*, or *after* the model-tool cycle (e.g., `guardrail`, `enrich_context`, `agent`, `tools`, `format_output`).
3. **The Routing Logic:** Using conditional edges or **`Command(update=..., goto=...)`** to dynamically choose the next node alongside state updates.

---

## 3. Why It Is Important

- **Clean Separation of Concerns:** Policy checks, enrichment, tool execution, and structured formatting stay modular, testable Python functions instead of being stuffed into one giant system prompt.
- **Deterministic Guarantees:** Input sanitization and output schema enforcement happen in code — not by politely asking the LLM.
- **First-Class State:** Typed state fields avoid parsing answers back out of prose downstream.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`MessagesState` Subclass** | Inherits `messages: Annotated[list[AnyMessage], add_messages]` while adding custom fields. |
| **`Command(update=..., goto=...)`** | LangGraph primitive (`langgraph.types.Command`) returning both a state delta and the next node name(s) in one step. |
| **`Literal[...]` Return Hint** | Type annotation on a node returning `Command` (e.g., `Command[Literal["agent", "reject"]]`) so LangGraph can validate and render graph edges accurately. |
| **Pre-Model Node** | Runs before LLM invocation (guardrails, PII scrubbing, dynamic prompt/context assembly). |
| **Post-Model / Finalizer Node** | Converts raw messages and tool evidence into a validated structured payload before `END`. |
| **Middleware (`create_agent`)** | Composable hooks (`AgentMiddleware`) in LangChain 1.x for cross-cutting concerns without rewriting graph topology. |

---

## 5. How It Works Internally

When a node returns `Command(update={"blocked": True}, goto="reject")`:
1. LangGraph applies the `update` dict through each state field's reducer (just like a normal node return).
2. Instead of consulting static outgoing edges, LangGraph schedules the node(s) named in `goto` for the next superstep.
3. Declaring the return type annotation `-> Command[Literal["agent", "reject"]]` lets `graph.get_graph().draw_mermaid()` render the dynamic branches accurately.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> G["guardrail<br/>Command(update, goto)"]
    G -- "unsafe input" --> R["reject<br/>Safe refusal"]
    G -- "safe input" --> A["agent<br/>Call LLM with enriched state"]
    A --> D{"tools_condition"}
    D -- "has tool_calls" --> T["tools (ToolNode)"]
    T --> A
    D -- "final text" --> F["format_output<br/>Build structured dict"]
    R --> E(["END"])
    F --> E
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Current APIs (`langgraph>=1.0.0`, `langchain>=1.0.0`)

| API | Package | Purpose |
| :--- | :--- | :--- |
| `StateGraph(CustomState)` | `langgraph.graph` | Builds custom agent graphs with full topology control. |
| `MessagesState` | `langgraph.graph` | Base `TypedDict` with `add_messages` reducer. |
| `Command(update=..., goto=...)` | `langgraph.types` | Dynamic routing + state update from inside a node. |
| `ToolNode`, `tools_condition` | `langgraph.prebuilt` | Stable tool execution and branching primitives inside custom graphs. |
| `create_agent(..., state_schema=..., middleware=[...])` | `langchain.agents` | High-level alternative when standard loop + middleware suffices (replaces deprecated `langgraph.prebuilt.create_react_agent`). |

> **Deprecation Warning:** `langgraph.prebuilt.create_react_agent` is deprecated in LangGraph v1. Prefer `langchain.agents.create_agent` or a custom `StateGraph`.

---

## 8. Syntax & Code Explanations

```python
from typing import Literal
from langgraph.types import Command
from langchain_core.messages import AIMessage

def guardrail_node(state: CustomAgentState) -> Command[Literal["agent", "reject"]]:
    latest = str(state["messages"][-1].content).lower()
    if "drop table" in latest or "ssn" in latest:
        return Command(
            update={"blocked": True, "trace": ["guardrail:blocked"]},
            goto="reject",
        )
    return Command(
        update={"blocked": False, "trace": ["guardrail:passed"]},
        goto="agent",
    )
```

Why `Command` shines here:
- You do **not** have to duplicate the check inside a separate conditional edge function.
- The state update (`blocked=True`) and branch decision (`goto="reject"`) stay atomic and co-located.

---

## 9. Step-by-Step Implementation

1. Define `CustomAgentState(MessagesState)` with domain fields (`user_role`, `blocked`, `structured_response`, `trace`).
2. Add a `guardrail` node returning `Command[Literal["agent", "reject"]]`.
3. Add the `reject` node emitting a safe `AIMessage` and linking to `END`.
4. Add `agent` and `tools` (`ToolNode`) nodes for the core reasoning cycle.
5. Route non-tool `agent` outputs to a `format_output` node that packages `structured_response` and connects to `END`.
6. Compile and verify **both** the normal path and the blocked path offline.

---

## 10. Practical Examples

See [code/01_custom_agent.py](./code/01_custom_agent.py). It demonstrates:
- A `CustomAgentState` subclassing `MessagesState` with `trace` (reducer `operator.add`), `blocked`, `tool_calls_made`, and `structured_response`.
- A `guardrail` node using **`Command`** to route normal requests to `"agent"` and unsafe requests (`"drop table"`) straight to `"reject"`.
- A `format_output` finalizer node attaching a clean structured dictionary to state before `END`.

---

## 11. Expected Output

*(Illustrative output — `langgraph` is not preinstalled in the audit environment; run locally with `langgraph>=1.0.0` and `langchain-core>=1.0.0` to reproduce.)*

```text
=== 1. Normal Request ===
Trace: ['guardrail:passed', 'agent', 'tools', 'agent', 'format_output']
Structured response: {'status': 'ok', 'answer': 'Account status: active (plan: enterprise).', 'tool_calls_made': 1, 'blocked': False}

=== 2. Blocked Request (Command -> reject) ===
Trace: ['guardrail:blocked', 'reject']
Structured response: {'status': 'blocked', 'answer': 'Request blocked by input safety policy.', 'tool_calls_made': 0, 'blocked': True}

All assertions passed.
```

---

## 12. Real-World Applications

- **Enterprise Support Assistants:** Pre-node loads tenant entitlements, blocks forbidden actions, runs tools, and outputs structured ticket JSON.
- **Compliance & Finance Agents:** Mandatory PII/policy gate before any external model sees user text.
- **RAG + Tool Hybrids:** Pre-fetching mandatory policy documents before entering the dynamic tool loop.
- **API Backends:** Returning strictly typed `structured_response` dicts alongside user-facing prose.

---

## 13. Advantages & Limitations

**Advantages**
- Total control over state schema, node order, guards, and structured outputs.
- Atomic state-update + routing via `Command` removes duplicate branching logic.
- Clean unit testability for each node independently.

**Limitations**
- More boilerplate than `create_agent` for simple tool loops.
- `Command` hides routing edges unless annotated with `Literal[...]` (making visualization harder if omitted).

---

## 14. Common Mistakes & Troubleshooting

1. **Missing `Literal[...]` on `Command` nodes:** Without the return annotation, graph inspection/Mermaid rendering cannot discover dynamic destinations.
2. **Mixing static edges with `Command(goto=...)` unintentionally:** If a node both returns `Command(goto="b")` *and* has a static edge `add_edge("a", "c")`, LangGraph may execute both `"b"` and `"c"`!
3. **Forgetting reducers on list fields:** Without `Annotated[list[str], operator.add]`, `trace` keeps only the last node's value instead of accumulating.
4. **Reimplementing `create_agent` middleware by hand:** If all you need is summarization or call limits on a standard loop, `create_agent` middleware is simpler.

---

## 15. Best Practices

- Prefer **`create_agent` + `middleware`** for standard loops with cross-cutting policies (PII, call caps, summarization, HITL).
- Drop down to **`StateGraph` + `Command`** when topology itself is domain-specific (custom stages, multi-exit finalizers, parallel branches).
- Always annotate `Command[Literal[...]]` return types.
- Keep `guardrail` and `format_output` nodes pure and deterministic so they are trivial to unit-test.

---

## 16. Comparison with Related Concepts

| Approach | Flexibility | Boilerplate | Best Fit |
| :--- | :--- | :--- | :--- |
| **`create_agent` (no middleware)** | Low | Minimal | Fast prototypes & simple Q&A tools |
| **`create_agent` + `middleware`** | Medium | Low | Standard ReAct loop + PII/limits/summarization/HITL |
| **Custom `StateGraph` + `Command` (this lesson)** | Very high | Medium | Custom state, pre/post stages, domain routing |

---

## 17. Key Takeaways

1. Custom `StateGraph` agents give you deterministic control *around* the probabilistic LLM loop.
2. `Command(update=..., goto=...)` merges state mutation and routing cleanly — always type-annotate its `Literal[...]` destinations.
3. Subclass `MessagesState` with explicit reducers so domain data stays structured instead of buried in chat text.
4. Choose the lightest abstraction: `create_agent` + middleware first, custom `StateGraph` when topology demands it.

---

## 18. Interview Questions & Answers

**Q1: How does `Command` differ from `add_conditional_edges`?**
**A:** `add_conditional_edges` separates state updates (in the node) from routing (in a separate router function). `Command(update=..., goto=...)` combines both in one atomic return value inside the node itself, avoiding duplicated condition logic.

**Q2: What happens if a node returns `Command(goto="node_b")` AND also has `builder.add_edge("this_node", "node_c")`?**
**A:** Both outgoing paths can trigger — the static edge runs alongside the `Command` destination. Avoid attaching redundant static outgoing edges to nodes whose routing is fully governed by `Command`.

**Q3: Why annotate a node return type as `Command[Literal["agent", "reject"]]`?**
**A:** LangGraph reads the `Literal` destinations statically to construct and visualize the graph topology (`draw_mermaid()`), and type checkers verify that only valid node names are used.

**Q4: When should you add a `format_output` node instead of relying solely on the LLM's final message?**
**A:** When downstream callers (REST APIs, UI cards, databases) require guaranteed metadata fields (status, tool count, citations, policy flags) computed deterministically from state rather than trusting prose formatting.

**Q5: How do `create_agent` middleware hooks relate to custom `StateGraph` nodes?**
**A:** Middleware hooks intercept the standard loop at well-defined lifecycle points (before/after model or tool calls) with minimal boilerplate. Custom `StateGraph` nodes are preferable when you need arbitrary extra nodes, non-linear topology, or custom multi-stage workflows.

---

## 19. Official Documentation & References

- [LangGraph Graph API (`Command`, `StateGraph`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Agents (`create_agent`, `middleware`)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

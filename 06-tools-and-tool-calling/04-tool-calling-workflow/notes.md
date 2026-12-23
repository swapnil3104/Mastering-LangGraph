# Notes — Tool-Calling Workflow

> Module: **06 — Tools & Tool Calling** | Lesson: **04 — Tool-Calling Workflow**

## 1. Introduction

A single tool call answers simple lookups ("What is the weather in Tokyo?"). Real-world tasks are **multi-step**: look up a customer's order ID, fetch its shipping status, calculate whether it qualifies for a delay credit, and then compose a clear explanation. That requires a **feedback loop** where the model observes tool results and decides whether to call another tool or stop.

LangGraph was specifically designed for these **cyclic workflows** with deterministic routing, checkpointing, and bounded execution.

---

## 2. What Is the Concept?

A **tool-calling workflow** is a stateful graph loop connecting:
- A **model node** (`llm.bind_tools(tools).invoke(state["messages"])`)
- A **conditional router** (`tools_condition`) inspecting the latest `AIMessage` for `tool_calls`
- A **tool node** (`ToolNode(tools)`) executing requested calls and returning `ToolMessage`s back to the model node

The cycle repeats until the model emits an `AIMessage` with no `tool_calls` (or hits a safety stop such as `recursion_limit`).

---

## 3. Why It Is Important

- **Enables multi-step reasoning:** Tool B can consume IDs or values discovered by Tool A.
- **Explicit control flow:** Custom nodes (logging, auth, PII scrubbing, budget checks) can sit anywhere around the loop.
- **Bounded reliability:** LangGraph's `recursion_limit` prevents runaway API bills if a model keeps retrying.
- **Full observability:** Every superstep emits clean state snapshots you can stream, inspect, or checkpoint.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`MessagesState`** | Prebuilt `TypedDict` with `messages: Annotated[list[AnyMessage], add_messages]`. |
| **`add_messages`** | Reducer appending new messages (and updating messages sharing the same `id`) instead of overwriting state. |
| **`tools_condition`** | Prebuilt conditional edge function returning `"tools"` if `AIMessage.tool_calls` is non-empty, else `"__end__"`. |
| **`START` / `END`** | Sentinel graph nodes marking entry and termination (`END == "__end__"`). |
| **`recursion_limit`** | Runtime config key (`config={"recursion_limit": 25}`) capping maximum graph supersteps per invocation. |
| **ReAct Loop** | *Reason → Act → Observe* cycle realized naturally by `model → tools → model`. |

---

## 5. How It Works Internally

1. `START` enters the `model` node with the initial `HumanMessage`.
2. `model` invokes `bound_llm.invoke(state["messages"])` and returns `{"messages": [ai_msg]}`.
3. `add_messages` appends `ai_msg` to `state["messages"]`.
4. `tools_condition(state)` inspects `state["messages"][-1]`:
   - If `isinstance(last, AIMessage)` and `len(last.tool_calls) > 0` → returns `"tools"`.
   - Otherwise → returns `"__end__"`.
5. If routed to `"tools"`, `ToolNode` executes all calls in `ai_msg.tool_calls` and appends `ToolMessage`(s).
6. Unconditional edge `"tools" -> "model"` sends the updated history back to the LLM.
7. Steps 2–6 repeat until the model emits a plain answer without `tool_calls` (or `GraphRecursionError` triggers if `recursion_limit` is exceeded).

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    S((START)) --> M["model node\n(llm.bind_tools)"]
    M --> C{"tools_condition\nhas tool_calls?"}
    C -- "tools" --> T["tools node\n(ToolNode)"]
    T --> M
    C -- "__end__" --> E((END))
```

Multi-step chaining trace example:

```mermaid
sequenceDiagram
    participant U as User
    participant M as model node
    participant T as ToolNode

    U->>M: "Where is Alice's latest order?"
    M-->>T: tool_call: find_latest_order(customer="Alice")
    T-->>M: ToolMessage("ORD-402")
    M-->>T: tool_call: get_shipment_status(order_id="ORD-402")
    T-->>M: ToolMessage("Delayed — arriving Friday")
    M-->>U: "Alice's latest order (ORD-402) is delayed and arriving Friday."
```

---

## 7. Important APIs, Classes, Methods & Parameters

### `tools_condition` (`langgraph.prebuilt.tools_condition`)
```python
def tools_condition(
    state: list[AnyMessage] | dict[str, Any] | BaseModel,
    messages_key: str = "messages",
) -> Literal["tools", "__end__"]: ...
```
- Notice the optional `messages_key` parameter if your custom state does not use `"messages"`.
- In `add_conditional_edges("model", tools_condition)`: LangGraph maps `"tools"` to the node named `"tools"` and `"__end__"` to `END`. If your tool node has a different name (e.g., `"execute_tools"`), pass a path map: `{"tools": "execute_tools", "__end__": END}`.

### `langchain.agents.create_agent` (`>=1.0.0`)
- Standard prebuilt high-level agent constructor (replaces deprecated `langgraph.prebuilt.create_react_agent`).
- Accepts `model`, `tools`, `system_prompt`, and `middleware` for rapid assembly when you do not need custom graph edges.

---

## 8. Syntax & Code Explanations

```python
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

def call_model(state: MessagesState) -> dict:
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response]}

workflow = StateGraph(MessagesState)
workflow.add_node("model", call_model)
workflow.add_node("tools", ToolNode(tools))

workflow.add_edge(START, "model")
workflow.add_conditional_edges("model", tools_condition)
workflow.add_edge("tools", "model")

app = workflow.compile()
result = app.invoke(
    {"messages": [("user", "Check Alice's latest order status.")]},
    config={"recursion_limit": 10},
)
```

Notice `workflow.add_edge("tools", "model")` is what creates the **cycle**. Without it (if you routed `"tools" -> END`), the raw `ToolMessage` would be returned directly to the user without LLM synthesis.

---

## 9. Step-by-Step Implementation

1. Define a state schema (`MessagesState` or a custom `TypedDict` with `add_messages` and optional `step_count`).
2. Implement your tools with clear docstrings and strict types.
3. Bind tools once outside the node: `bound_llm = llm.bind_tools(tools)`.
4. Write the `model` node function returning `{"messages": [bound_llm.invoke(state["messages"])]}`.
5. Register `model` and `ToolNode(tools)` nodes on `StateGraph`.
6. Wire `START -> model`, conditional edge `model -> tools_condition`, and back-edge `tools -> model`.
7. Compile and invoke with an explicit `config={"recursion_limit": 10}` safety cap.
8. Inspect the full message sequence to verify `HumanMessage → AIMessage → ToolMessage → ... → AIMessage`.

---

## 10. Practical Examples

See [code/01_tool_calling_workflow.py](./code/01_tool_calling_workflow.py). It implements:
- A complete `StateGraph` with custom state tracking `tool_steps`.
- Two chained tools (`find_latest_order` → `get_shipment_status`).
- `tools_condition` routing with an explicit `max_steps` safety check.
- A deterministic multi-step fake chat model driving 2 tool hops and final synthesis.
- Step-by-step trace printing and strict `assert` verification of message ordering and step counts.

---

## 11. Expected Output

> **Illustrative Output:** `langgraph` and `langchain` are not preinstalled in this audit environment. Running `python 06-tools-and-tool-calling/04-tool-calling-workflow/code/01_tool_calling_workflow.py` with `langgraph>=1.0.0` and `langchain>=1.0.0` produces:

```text
=== Workflow Execution Trace ===
[0] HumanMessage: Where is Alice's latest order?
[1] AIMessage: tool_calls=['find_latest_order']
[2] ToolMessage (find_latest_order): ORD-402
[3] AIMessage: tool_calls=['get_shipment_status']
[4] ToolMessage (get_shipment_status): Order ORD-402 is delayed — arriving Friday.
[5] AIMessage: Alice's latest order is ORD-402. Status: Order ORD-402 is delayed — arriving Friday.

Total tool rounds: 2
=== Loop Guard Test (recursion_limit) ===
Caught expected GraphRecursionError on runaway model.
All assertions passed!
```

---

## 12. Real-World Applications

- **Order & support triage:** Look up account → fetch order → check carrier → draft resolution.
- **Incident investigation copilots:** Fetch alert → pull recent deploys → inspect service logs → summarize root cause.
- **Research pipelines:** Search papers → fetch abstract → extract key metrics → synthesize briefing.
- **Automated SQL debugging:** Generate SQL → run query → read syntax error → fix and re-run SQL.

---

## 13. Advantages & Limitations

### Advantages
- Full visibility and control over every transition, state field, and safety limit.
- Easy to insert approval gates (HITL), memory trimming, or routing branches between `model` and `tools`.
- Deterministic graph execution makes debugging and streaming straightforward.

### Limitations
- **Unbounded risk if unguarded:** Without `recursion_limit` or a step budget, a confused LLM can ping-pong between `model` and `tools`.
- **Context growth:** Long tool loops accumulate large `ToolMessage`s, increasing latency and token costs unless pruned or summarized.
- **Slightly more code than `create_agent`:** For vanilla tool loops, `langchain.agents.create_agent` requires fewer lines.

---

## 14. Common Mistakes & Troubleshooting

1. **Forgetting the back-edge `tools -> model`:** Graph terminates immediately after tool execution without generating a natural-language reply.
2. **Naming the tool node something other than `"tools"` without a path map:** `add_conditional_edges("model", tools_condition)` expects a node literally named `"tools"` unless you pass `{"tools": "my_tools", "__end__": END}`.
3. **Overwriting `messages` instead of appending:** Using `messages: list[AnyMessage]` without the `add_messages` reducer erases prior conversation and breaks `tool_call_id` history.
4. **Calling `llm.bind_tools(tools)` inside a loop on a stateful mock:** Always keep message history clean and bind tools deterministically.
5. **Relying solely on `GraphRecursionError` in UX:** Pair `recursion_limit` with a graceful `max_steps` check so users receive a helpful partial summary instead of a raw exception.

---

## 15. Best Practices

- Always set an explicit `recursion_limit` (e.g., `10–25`) for production invocations.
- Track a `tool_steps` counter when you want a graceful fallback message before hard-failing.
- Use `MessagesState` when you only need messages; subclass or define a custom `TypedDict` with `add_messages` when adding counters, tenant IDs, or extracted entities.
- Name your tool node `"tools"` so `tools_condition` works cleanly with zero extra mapping.
- Prefer `langchain.agents.create_agent` for standard loops, and drop down to custom `StateGraph` + `ToolNode` + `tools_condition` whenever you need bespoke routing or custom nodes.

---

## 16. Comparison with Related Concepts

| Pattern | Setup Effort | Custom Nodes / Branches | Recommended Use Case |
| :--- | :--- | :--- | :--- |
| **Manual Python `while` loop** | Medium | Ad-hoc | Quick experiments without checkpointing |
| **`StateGraph` + `ToolNode` + `tools_condition`** | Low–Medium | Full freedom | Production workflows with custom guardrails, HITL, or branching |
| **`langchain.agents.create_agent` (`>=1.0.0`)** | Minimal | Via `middleware` hooks | Standard tool-calling agents |
| **`langgraph.prebuilt.create_react_agent`** | Deprecated | Legacy | Avoid in new code; migrate to `create_agent` |

---

## 17. Key Takeaways

- A tool-calling workflow is simply a **cycle** between a `model` node and a `ToolNode`, gated by `tools_condition`.
- The `add_messages` reducer is essential so tool calls and `ToolMessage`s accumulate intact.
- Multi-step chaining emerges naturally: each `ToolMessage` becomes context for the next `model` decision.
- Always guard cyclic graphs with `recursion_limit` and/or an explicit step counter.

---

## 18. Interview Questions & Answers

**Q1: What exact strings does `tools_condition` return?**
> **A:** It returns `"tools"` when the latest `AIMessage` contains a non-empty `tool_calls` list, and `"__end__"` (equivalent to `END`) otherwise.

**Q2: What happens if you omit `workflow.add_edge("tools", "model")`?**
> **A:** The graph stops after `ToolNode` finishes instead of looping back to the LLM. The final state ends on a `ToolMessage` rather than a synthesized assistant answer.

**Q3: Why must `state["messages"]` use the `add_messages` reducer in a tool-calling loop?**
> **A:** Without a reducer, returning `{"messages": [ai_msg]}` replaces the entire message list, destroying the `HumanMessage` and previous `AIMessage`/`ToolMessage` history required for multi-step reasoning and `tool_call_id` validation.

**Q4: How do you protect a production tool-calling workflow against infinite loops?**
> **A:** Combine two safeguards: (1) set `config={"recursion_limit": N}` at invoke time as a hard circuit breaker, and (2) optionally track a `max_steps` counter in state routed to a graceful fallback summary node so the user gets a helpful message instead of a `GraphRecursionError`.

**Q5: When should you choose a custom `StateGraph` over `langchain.agents.create_agent`?**
> **A:** Choose `create_agent` for standard single-agent tool loops (optionally customized via middleware). Choose a custom `StateGraph` with `ToolNode` and `tools_condition` when you need custom graph topology—such as deterministic pre/post-processing nodes, multi-agent routing, complex conditional branches, or custom termination rules.

---

## 19. Official Documentation & References

- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents)
- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

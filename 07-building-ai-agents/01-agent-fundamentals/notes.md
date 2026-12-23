# Notes — Agent Fundamentals

> Module: **07 — Building AI Agents** | Lesson: **01**

---

## 1. Introduction

Every production LLM system sits somewhere on a spectrum between **fixed code paths** and **model-driven control flow**. Before reaching for multi-agent orchestration, planning graphs, or reflection loops, strong engineers first ask a foundational question: *should the code control the next step, or should the LLM?* This lesson establishes the mental model, vocabulary, and LangGraph 1.x building blocks behind every AI agent in this module.

---

## 2. What Is the Concept?

An **AI agent** is a system in which an **LLM dynamically directs its own processes and tool usage**, maintaining control over how it accomplishes a task across one or more iterative steps until a stopping condition is met.

By contrast, a **workflow** orchestrates LLMs and tools through **predefined code paths** (chaining, branching, parallel fan-out). Both are valuable "agentic systems," and LangGraph treats them symmetrically as **graphs of stateful nodes and edges**.

```text
Workflow:  Input -> Step A -> Step B -> Step C -> Output          (code controls the loop)
Agent:     Input -> LLM -> [Tool? -> Run Tool -> LLM]* -> Output  (model controls the loop)
```

---

## 3. Why It Is Important

- **Reliability vs. Flexibility:** Workflows are cheaper, faster, and easier to test when the steps are known in advance. Agents excel when the required steps depend on intermediate observations that cannot be enumerated upfront.
- **Avoid Over-Agentifying:** Wrapping a fixed 3-step pipeline in an autonomous loop adds latency, non-determinism, token cost, and failure modes for zero benefit.
- **Unified Graph Abstraction:** Because LangGraph represents both workflows and agents as `StateGraph` instances, you can start with a deterministic workflow and selectively introduce dynamic loops *only* where needed.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Agent Harness / Runtime** | The loop that calls the model, executes requested tools, appends results to state, and enforces limits (e.g., `create_agent` or a compiled `StateGraph`). |
| **State** | The typed snapshot passed between nodes (typically a `TypedDict` such as `MessagesState`). |
| **Reducer** | A function (e.g., `add_messages`) defining how node updates merge into existing state rather than overwriting it. |
| **Tool Call** | A structured request emitted by an LLM (name + JSON arguments + call ID) asking the runtime to execute a function. |
| **Observation** | The `ToolMessage` returned by executing a tool call and appended back into message history. |
| **Superstep** | One discrete tick of LangGraph's Pregel-inspired runtime in which eligible nodes run and commit state updates. |
| **Recursion Limit** | Maximum number of supersteps allowed in a single graph invocation before raising `GraphRecursionError`. |
| **Autonomy Spectrum** | Fixed script → Prompt chain → Router → Single-agent loop → Plan-and-Execute → Multi-agent system. |

---

## 5. How It Works Internally

When LangGraph runs a minimal agent graph built on `MessagesState`:

1. **Input Normalization:** `graph.invoke({"messages": [HumanMessage(...)]})` seeds the `messages` channel using the `add_messages` reducer.
2. **Agent Superstep:** The `agent` node invokes the bound chat model with the full message list. The model returns an `AIMessage` either containing `tool_calls` (non-empty) or plain final text.
3. **Conditional Routing:** `tools_condition(state)` inspects the last message. If `tool_calls` is non-empty, it returns `"tools"`; otherwise it returns `END`.
4. **Tool Superstep:** `ToolNode` executes each requested tool call (in parallel by default), validates arguments against the tool's schema, and emits one `ToolMessage` per `tool_call_id`.
5. **Feedback Edge:** A static edge routes `"tools"` back to `"agent"`. The model now sees its previous request *and* the `ToolMessage` observation.
6. **Termination:** The loop exits cleanly when the model emits an `AIMessage` without `tool_calls`, or terminates with an error when `recursion_limit` is hit.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> A["agent node<br/>Call LLM with messages"]
    A --> D{"tools_condition:<br/>has tool_calls?"}
    D -- "Yes" --> T["tools node (ToolNode)<br/>Execute tool(s) -> ToolMessage"]
    T --> A
    D -- "No" --> E(["END<br/>Return final AIMessage"])
```

Compare that cyclic **agent** against an acyclic **workflow**:

```mermaid
flowchart LR
    WS(["START"]) --> W1["classify"] --> W2["fetch_data"] --> W3["summarize"] --> WE(["END"])
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Current APIs (`langgraph>=1.0.0`, `langchain>=1.0.0`)

| API | Package | Purpose |
| :--- | :--- | :--- |
| `create_agent(model, tools, *, system_prompt, middleware, checkpointer, store, state_schema, context_schema)` | `langchain.agents` | Recommended high-level prebuilt agent harness built on LangGraph, with composable `middleware` hooks (`SummarizationMiddleware`, `ModelCallLimitMiddleware`, `ToolCallLimitMiddleware`, `HumanInTheLoopMiddleware`, `PIIMiddleware`). |
| `StateGraph(state_schema)` | `langgraph.graph` | Core builder for custom workflows and agents. |
| `START`, `END` | `langgraph.graph` | Sentinel entry and exit nodes. |
| `MessagesState` | `langgraph.graph` | Convenience `TypedDict` with `messages: Annotated[list[AnyMessage], add_messages]`. |
| `ToolNode(tools)` | `langgraph.prebuilt` | Stable node that executes tool calls from the latest `AIMessage` and returns `ToolMessage`s. |
| `tools_condition` | `langgraph.prebuilt` | Stable conditional edge returning `"tools"` if the latest `AIMessage` has `tool_calls`, else `END`. |
| `Command(update=..., goto=...)` | `langgraph.types` | Combines a state update and dynamic next-node routing in a single return value. |
| `config={"recursion_limit": N}` | Runnable config | Caps maximum supersteps per invocation (default `25`). |

> **Deprecation Warning (`>=1.0.0`):** `langgraph.prebuilt.create_react_agent` is **deprecated** in LangGraph v1 (scheduled for removal in v2.0). Use `from langchain.agents import create_agent` for prebuilt agents. `ToolNode` and `tools_condition` are **not** deprecated and remain the standard primitives for custom `StateGraph` agents.

---

## 8. Syntax & Code Explanations

```python
from langchain.agents import create_agent

# High-level prebuilt agent (LangChain 1.x / LangGraph 1.x)
# Under the hood this compiles a LangGraph StateGraph with middleware hooks.
agent = create_agent(
    model="openai:gpt-4o",
    tools=[get_weather],
    system_prompt="You are a concise assistant.",
    middleware=[],
)
```

When you need full visibility or custom state/routing, drop down to `StateGraph`:

```python
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

builder = StateGraph(MessagesState)
builder.add_node("agent", call_model)
builder.add_node("tools", ToolNode(tools))
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition)
builder.add_edge("tools", "agent")
graph = builder.compile()
```

---

## 9. Step-by-Step Implementation

1. **Define tools** with `@tool`, accurate type annotations, and clear docstrings (models read the schema and docstring to decide *when* and *how* to call them).
2. **Define state** using `MessagesState` (or a custom `TypedDict` subclassing `MessagesState` when tracking counters, user context, or structured artifacts).
3. **Write the `agent` node** that invokes `model.bind_tools(tools)` on `state["messages"]` and returns `{"messages": [response]}`.
4. **Add `ToolNode(tools)`** to run tool calls and emit matching `ToolMessage`s.
5. **Wire edges:** `START -> "agent"`, conditional `"agent" -> tools_condition` (`"tools"` or `END`), and `"tools" -> "agent"`.
6. **Compile and invoke** with an explicit `recursion_limit`.

---

## 10. Practical Examples

See the complete offline-runnable script: [code/01_agent_fundamentals.py](./code/01_agent_fundamentals.py).

It builds and runs **two** graphs using a deterministic fake chat model (zero network, zero API keys):
1. A **deterministic 2-step workflow** (`START -> lookup -> summarize -> END`) that always runs the exact same sequence.
2. A **minimal `StateGraph` agent** (`START -> agent <-> tools -> END`) that chooses whether to call `get_service_status` based on the input question and stops as soon as it has enough information.

---

## 11. Expected Output

*(Illustrative output — `langgraph` is not preinstalled in the audit environment; run locally with `langgraph>=1.0.0` and `langchain-core>=1.0.0` to reproduce.)*

```text
=== 1. Deterministic Workflow ===
Workflow trace: ['lookup', 'summarize']
Workflow output: Service payments is healthy (latency 18ms).

=== 2. Minimal Agent (tool needed) ===
Message types: ['HumanMessage', 'AIMessage', 'ToolMessage', 'AIMessage']
Final answer: Status check complete: payments is healthy (latency 18ms).

=== 3. Minimal Agent (no tool needed) ===
Message types: ['HumanMessage', 'AIMessage']
Final answer: I can check service health when you name a service.

All assertions passed.
```

---

## 12. Real-World Applications

- **Deterministic Workflows:** Document ETL, structured extraction, invoice parsing, fixed-step report generation, CI/CD release note pipelines.
- **Agents:** Customer support triage with variable CRM/order lookups, incident investigation across logs and dashboards, coding assistants that edit/test/fix iteratively, open-ended research assistants.
- **Hybrids (most production apps):** A deterministic outer workflow wrapping a bounded single-purpose agent node for the genuinely ambiguous step.

---

## 13. Advantages & Limitations

| Dimension | Deterministic Workflow | AI Agent |
| :--- | :--- | :--- |
| **Predictability** | Very high (same path every run) | Lower (model chooses path) |
| **Latency & Cost** | Bounded and easy to estimate | Variable (depends on loop count) |
| **Flexibility** | Rigid — fails on unanticipated branches | High — adapts to tool observations |
| **Testing** | Straightforward unit tests | Requires trajectory + outcome evals |
| **Best For** | Well-specified, repeatable SOPs | Open-ended, observation-driven tasks |

---

## 14. Common Mistakes & Troubleshooting

1. **Using an agent when a workflow suffices:** If your prompt describes a rigid step-by-step recipe ("first call A, then always call B, then format as C"), write edges in code instead.
2. **Forgetting to bind tools:** Calling the raw model instead of `model.bind_tools(tools)` yields plain text with empty `tool_calls`, so `tools_condition` immediately exits to `END`.
3. **Mismatched `tool_call_id`:** Every `ToolMessage` must reference the exact `id` from the preceding `AIMessage.tool_calls` entry, or chat model APIs reject the conversation history. (`ToolNode` handles this automatically.)
4. **No `recursion_limit` tuning:** Default `recursion_limit=25` can be too low for deep tasks or too high for cost-sensitive endpoints.
5. **Using deprecated `create_react_agent`:** In new code targeting LangGraph 1.x+, prefer `langchain.agents.create_agent` or an explicit `StateGraph`.

---

## 15. Best Practices

- **Start simple:** Add autonomy only when deterministic code paths demonstrably break down.
- **Make state explicit:** Keep counters, flags, and validated results in typed state fields instead of hiding them in prompt text.
- **Keep tool interfaces narrow:** Clear names, strict schemas, and concise docstrings improve tool-selection accuracy far more than longer system prompts.
- **Test offline first:** Use deterministic fake chat models to verify routing, edge cases, and stop conditions in fast CI unit tests.
- **Always bound loops:** Combine `recursion_limit` with domain-specific stop conditions (max tool calls, max retries).

---

## 16. Comparison with Related Concepts

| Concept | Control Mechanism | Typical Use |
| :--- | :--- | :--- |
| **Chain / Pipeline** | Fixed linear edges | Translation → summarization → formatting |
| **Router** | Single conditional branch | Classify intent → send to specialized handler |
| **Single Agent (this lesson)** | Cyclic LLM ↔ Tool loop | Dynamic multi-step lookup & synthesis |
| **Plan-and-Execute (Lesson 06)** | Explicit plan list + executor + replanner | Long-horizon tasks with dependencies |
| **Reflection (Lesson 08)** | Generator ↔ Critic loop | High-quality drafting, code/doc refinement |

---

## 17. Key Takeaways

1. An agent differs from a workflow because **the model chooses the next action in a loop**, not hard-coded control flow.
2. LangGraph models both workflows and agents identically using `StateGraph`, nodes, edges, and reducers.
3. In LangGraph 1.x / LangChain 1.x, `langchain.agents.create_agent` is the recommended prebuilt harness (replacing deprecated `langgraph.prebuilt.create_react_agent`), while `StateGraph`, `ToolNode`, and `tools_condition` remain core primitives.
4. Most reliable production systems are **hybrids**: deterministic outer orchestration with tightly scoped, bounded agent loops inside.

---

## 18. Interview Questions & Answers

**Q1: What is the practical difference between an LLM workflow and an AI agent?**
**A:** In a workflow, application code dictates the sequence of model and tool calls (e.g., chaining, routing, parallel fan-out). In an agent, the LLM inspects state and observations and dynamically decides which tool to call next and when to stop. Workflows offer predictability, lower latency, and simpler testing; agents handle ambiguous, observation-dependent tasks.

**Q2: What five components define a functioning AI agent?**
**A:** (1) A reasoning model capable of structured tool calling, (2) a bounded set of well-documented tools, (3) a cyclic execution loop/runtime, (4) shared state that accumulates actions and observations (e.g., `MessagesState`), and (5) explicit termination conditions (`END`, `recursion_limit`, or call budgets).

**Q3: When should you choose `langchain.agents.create_agent` over a hand-written `StateGraph`?**
**A:** Use `create_agent` when the standard model-tools loop plus composable `middleware` (summarization, call limits, PII redaction, HITL) covers your needs — it is concise and maintained. Drop down to `StateGraph` when you need custom graph topology, non-standard state transitions, multi-stage pipelines (planning, reflection, supervision), or fine-grained `Command`-based routing.

**Q4: Why did LangGraph 1.0 deprecate `langgraph.prebuilt.create_react_agent`?**
**A:** To consolidate high-level agent abstractions in `langchain.agents.create_agent` — which runs directly on LangGraph's runtime and adds a structured `middleware` architecture — while keeping LangGraph focused on low-level, durable graph orchestration primitives (`StateGraph`, `ToolNode`, `tools_condition`, `Command`).

**Q5: How does `add_messages` prevent agents from losing conversation context?**
**A:** Without a reducer, returning `{"messages": [ai_msg]}` from a node would overwrite the entire `messages` list. The `add_messages` reducer appends new messages (and updates existing ones when IDs match), preserving the full `HumanMessage` → `AIMessage` → `ToolMessage` trajectory across supersteps.

**Q6: How do you test an agent architecture deterministically without spending LLM tokens?**
**A:** Inject a fake `BaseChatModel` subclass that implements `_generate` and `bind_tools` to emit scripted `AIMessage` responses (including `tool_calls`). This lets unit tests assert exact routing paths, tool arguments, state updates, and stop conditions offline in milliseconds.

---

## 19. Official Documentation & References

- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

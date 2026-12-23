# Notes — ReAct Agent

> Module: **07 — Building AI Agents** | Lesson: **02**

---

## 1. Introduction

**ReAct** (short for **Reasoning and Acting**, introduced by Yao et al. in 2022) is the single most influential design pattern in modern AI agents. Rather than asking an LLM to guess an entire multi-step answer from parametric memory (pure Chain-of-Thought) or blindly firing API calls without explaining *why* (pure Acting), ReAct alternates **reasoning** and **tool execution** in a loop grounded by real observations.

---

## 2. What Is the Concept?

In a ReAct agent, each cycle consists of:
1. **Thought (Reason):** The model reviews the user goal and all prior observations, deciding what information is still missing.
2. **Action (Act):** The model emits a structured tool call (name + validated JSON arguments).
3. **Observation:** The runtime runs the tool and feeds the returned `ToolMessage` back into the model's context.
4. **Repeat or Finish:** Once the model has enough grounded evidence, it emits a final `AIMessage` with no `tool_calls`.

Early ReAct implementations parsed text like `Thought: ... Action: search[...]`. Modern **LangGraph 1.x / LangChain 1.x** ReAct agents use **native structured tool calling** (`AIMessage.tool_calls` + `ToolMessage`), which is dramatically more reliable than regex-parsing free text.

---

## 3. Why It Is Important

- **Grounding Reduces Hallucinations:** Every intermediate claim can be backed by a real tool observation instead of stale parametric memory.
- **Error Recovery:** If a query returns empty results or an error message, the model can inspect the observation and *adapt* its next call.
- **Interpretability & Debuggability:** The message history forms an auditable reasoning-and-action trace (`Human → AI(call) → Tool(obs) → AI(call) → Tool(obs) → AI(final)`).
- **Composable Foundation:** Nearly every higher-level pattern (Plan-and-Execute executors, Reflection, Supervisor workers) uses a ReAct loop internally as a building block.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Reasoning Trace** | Model content or structured thinking explaining *why* the next action is selected. |
| **Action / Tool Call** | Dict `{name, args, id, type: "tool_call"}` inside `AIMessage.tool_calls`. |
| **Observation** | A `ToolMessage(content=..., tool_call_id=...)` appended after tool execution. |
| **Multi-Hop Reasoning** | Chaining multiple tool calls where hop 2's arguments depend on hop 1's output. |
| **Parallel Tool Calling** | Emitting multiple independent tool calls in a single `AIMessage` (executed together by `ToolNode`). |
| **Middleware Hook** | In `langchain.agents.create_agent`, composable wrappers that intercept model/tool calls (limits, summarization, HITL, PII). |

---

## 5. How It Works Internally

```text
Input: "What is the total cost of 3 Pro licenses including Acme Corp's discount?"

Turn 1 (agent):  Thought: Need Pro license unit price first.
                 Action:  lookup_plan_price(plan="pro")
Turn 1 (tools):  Observation: ToolMessage("49.0")

Turn 2 (agent):  Thought: Have unit price (49.0). Now need Acme Corp discount rate.
                 Action:  lookup_customer_discount(customer="Acme Corp")
Turn 2 (tools):  Observation: ToolMessage("0.20")

Turn 3 (agent):  Thought: Compute 3 * 49.0 * (1 - 0.20) = 117.60. Ready to answer.
                 Final:   AIMessage("Total cost for 3 Pro licenses with 20% discount is $117.60.")
```

Inside LangGraph:
- `add_messages` appends every `AIMessage` and `ToolMessage` to `state["messages"]`.
- `tools_condition` checks `bool(last_message.tool_calls)`.
- `ToolNode` maps each requested tool call name to the matching Python tool, invokes it (concurrently when multiple calls exist in one message), and returns `ToolMessage` objects matched by `tool_call_id`.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> M["reason_and_act<br/>LLM reads history & decides next step"]
    M --> C{"tools_condition:<br/>tool_calls present?"}
    C -- "Yes" --> T["ToolNode<br/>Execute tool(s) -> Observation"]
    T --> M
    C -- "No" --> E(["END<br/>Grounded final answer"])
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Option A — High-Level Prebuilt (`langchain>=1.0.0`)

```python
from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware, ToolCallLimitMiddleware

agent = create_agent(
    model="openai:gpt-4o",
    tools=[lookup_plan_price, lookup_customer_discount],
    system_prompt="Use tools to look up exact prices and discounts before answering.",
    middleware=[
        ModelCallLimitMiddleware(run_limit=8),
        ToolCallLimitMiddleware(run_limit=10),
    ],
)
```

> **Deprecation Warning:** `langgraph.prebuilt.create_react_agent` is **deprecated** in LangGraph v1 and scheduled for removal in v2.0. Always use `from langchain.agents import create_agent` for prebuilt ReAct agents.

### Option B — Transparent `StateGraph` (`langgraph>=1.0.0`)

| Primitive | Purpose |
| :--- | :--- |
| `StateGraph(MessagesState)` | Defines the cyclic graph over message history. |
| `ToolNode(tools)` | Stable executor node for tool calls (supports parallel calls and error handling). |
| `tools_condition` | Stable conditional edge returning `"tools"` or `END`. |
| `recursion_limit` | Passed in `config={"recursion_limit": N}` to cap total supersteps. |

---

## 8. Syntax & Code Explanations

A key subtlety in ReAct is handling **model output that contains both text reasoning (`content`) and `tool_calls`**:

```python
AIMessage(
    content="Thought: I know the unit price; now I need the discount rate.",
    tool_calls=[
        {
            "name": "lookup_customer_discount",
            "args": {"customer": "acme"},
            "id": "call_discount_1",
            "type": "tool_call",
        }
    ],
)
```

Because `AIMessage.tool_calls` is non-empty, `tools_condition` routes to `"tools"` regardless of whether `content` is empty or holds a reasoning trace. Keeping concise reasoning in `content` makes offline debugging and trace inspection straightforward.

---

## 9. Step-by-Step Implementation

1. Define focused, deterministic tools with `@tool` and clear docstrings.
2. Choose `create_agent` (for fast production setup with middleware) or `StateGraph` (for full control over nodes, prompts, and routing).
3. Wire `START -> agent -> tools_condition -> {tools, END}` and `tools -> agent`.
4. Add a `recursion_limit` (and optionally call-limit middleware or state counters).
5. Stream or inspect `result["messages"]` to verify every hop is grounded in a `ToolMessage`.

---

## 10. Practical Examples

See [code/01_react_agent.py](./code/01_react_agent.py) for an offline-runnable **multi-hop ReAct agent** that computes a discounted order quote in 2 hops:
1. Calls `lookup_plan_price` to fetch the per-seat price.
2. Calls `lookup_customer_discount` to fetch the customer's discount rate.
3. Calls `calculate_quote` (or computes deterministically) and synthesizes the final answer.

---

## 11. Expected Output

*(Illustrative output — `langgraph` is not preinstalled in the audit environment; run locally with `langgraph>=1.0.0` and `langchain-core>=1.0.0` to reproduce.)*

```text
Step 0 | HumanMessage: What is the total for 3 pro seats for acme?
Step 1 | AIMessage: Thought: First look up the unit price for the pro plan. | tool_calls=['lookup_plan_price']
Step 2 | ToolMessage: 49.0
Step 3 | AIMessage: Thought: Now look up the discount rate for acme. | tool_calls=['lookup_customer_discount']
Step 4 | ToolMessage: 0.2
Step 5 | AIMessage: Final answer: 3 pro seats for acme cost $117.60 (unit $49.00, 20% discount).

Verified 2 tool calls and grounded quote $117.60.
```

---

## 12. Real-World Applications

- **Support & Ops Copilots:** Look up order ID → fetch shipping status → check refund policy → answer customer.
- **Data Analysis Assistants:** Inspect schema → run SQL query → fix syntax error from DB feedback → summarize rows.
- **Research & Due Diligence:** Search docs → open relevant page → cross-check conflicting facts → cite sources.
- **Developer Agents:** Search symbol → read file → edit patch → run tests → iterate on failures.

---

## 13. Advantages & Limitations

**Advantages**
- Simple mental model and minimal boilerplate.
- Naturally adapts to unexpected tool outputs and errors.
- Grounded, inspectable step-by-step trace.

**Limitations**
- **Myopic Planning:** ReAct decides one step at a time; on 10+ step tasks it can lose track of the big picture or repeat work.
- **Context Growth:** Every observation stays in `messages`, inflating tokens and latency across long loops.
- **Non-Determinism:** Slight phrasing changes can trigger different tool orders or extra retries.

---

## 14. Common Mistakes & Troubleshooting

1. **Infinite identical tool calls:** The model ignores a failing observation and calls the same tool with the same args repeatedly. Fix: return actionable error messages and add duplicate-call detection or `ToolCallLimitMiddleware`.
2. **Legacy text-parsing prompts:** Manually writing `Thought:/Action:/Action Input:` prompts and regex parsers when using models that support native tool calling. Fix: use `bind_tools` / `ToolNode` / `create_agent`.
3. **Dropping `AIMessage` before `ToolMessage`:** Trimming message history blindly without preserving `(AIMessage, ToolMessage)` pairs breaks API contracts.
4. **Overloading the agent with arithmetic:** Models make rounding errors; expose a calculator/quote tool for exact math.
5. **Using deprecated `langgraph.prebuilt.create_react_agent`:** Migrate to `langchain.agents.create_agent`.

---

## 15. Best Practices

- Return **concise, structured observations** from tools so the context window stays lean.
- Enable **explicit limits** (`recursion_limit`, `ModelCallLimitMiddleware`, `ToolCallLimitMiddleware`).
- Log the full `messages` trajectory (or trace in LangSmith) during evaluation.
- Pair ReAct with **summarization middleware** for long sessions.
- Upgrade to **Plan-and-Execute** (Lesson 06) when tasks routinely exceed 5–6 sequential steps.

---

## 16. Comparison with Related Concepts

| Pattern | How It Decides Steps | Strength | Weakness |
| :--- | :--- | :--- | :--- |
| **Chain-of-Thought (CoT)** | Internal text only (no tools) | Zero tool latency | Cannot verify facts externally |
| **Act-Only** | Direct tool calls, no reasoning | Fast | Poor multi-hop recovery |
| **ReAct (this lesson)** | Interleaved reason ↔ act ↔ observe | Adaptable & grounded | Myopic on long horizons |
| **Plan-and-Execute (Lesson 06)** | Upfront plan + step execution | Global structure & cheaper executor | Higher upfront planning cost |

---

## 17. Key Takeaways

1. ReAct combines **reasoning** with **grounded tool observations** inside a cyclic loop.
2. Native tool calling (`AIMessage.tool_calls` + `ToolNode` + `tools_condition`) eliminates fragile regex action parsing.
3. In LangGraph 1.x+, prefer `from langchain.agents import create_agent` (with middleware) for prebuilt ReAct agents, or build explicitly with `StateGraph`.
4. Always guard ReAct loops with recursion/call limits and inspect full trajectories when debugging.

---

## 18. Interview Questions & Answers

**Q1: Why does ReAct outperform pure Chain-of-Thought on knowledge-intensive tasks?**
**A:** Pure CoT reasons solely over frozen parametric weights, so an early hallucinated fact propagates through every subsequent step. ReAct grounds each reasoning step in live tool observations, allowing the model to verify facts and correct wrong assumptions mid-flight.

**Q2: What happens if an LLM emits two tool calls in a single `AIMessage`?**
**A:** `tools_condition` returns `"tools"` once, and `ToolNode` executes both tool calls (concurrently by default), returning two `ToolMessage` objects matching each `tool_call_id` before routing back to the `agent` node.

**Q3: How do you replace deprecated `langgraph.prebuilt.create_react_agent` in LangGraph 1.0?**
**A:** Replace it with `from langchain.agents import create_agent`. Pass `model`, `tools`, `system_prompt`, and any cross-cutting `middleware` (such as `ModelCallLimitMiddleware`, `SummarizationMiddleware`, or `HumanInTheLoopMiddleware`).

**Q4: What are the classic signs that a task has outgrown plain ReAct?**
**A:** Frequently exceeding 6–8 hops, losing track of earlier constraints, re-calling already-completed tools, ballooning context tokens from raw tool outputs, or needing explicit approval/verification checkpoints between major phases. That's when Plan-and-Execute or custom `StateGraph` stages pay off.

**Q5: How do you safely trim message history in a ReAct loop?**
**A:** Never cut between an `AIMessage` with `tool_calls` and its corresponding `ToolMessage` responses. Trim on complete turn boundaries (or use `SummarizationMiddleware`) while preserving the system prompt and the most recent complete exchanges.

---

## 19. Official Documentation & References

- [ReAct: Synergizing Reasoning and Acting in Language Models (Yao et al., 2022)](https://arxiv.org/abs/2210.03629)
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)

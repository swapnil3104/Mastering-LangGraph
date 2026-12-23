# Notes — Tool-Using Agent

> Module: **07 — Building AI Agents** | Lesson: **03**

---

## 1. Introduction

In real applications, most agent failures are **not** exotic reasoning bugs — they are **tool interface bugs**: ambiguous tool names, weak parameter validation, giant unformatted JSON responses, or unhandled exceptions that crash the graph mid-run. This lesson shows how to turn a basic ReAct loop into a resilient **tool-using agent** that dispatches tools in parallel and recovers cleanly when a tool fails.

---

## 2. What Is the Concept?

A **tool-using agent** treats tools as **first-class API contracts** exposed to an LLM:
- Every tool has a clear **name**, **purpose docstring**, and **typed input schema**.
- The model may invoke **one or multiple tools in parallel** within a single `AIMessage`.
- The execution layer (`ToolNode`) validates inputs, executes calls safely, **captures exceptions as structured `ToolMessage` observations**, and returns them to the model so it can adjust and retry (or explain the limitation to the user).

---

## 3. Why It Is Important

- **Self-Correction Requires Feedback:** If a tool raises `ValueError("Order ORD-999 not found")` and the graph crashes, the user gets a 500 error. If `ToolNode` returns that message with `status="error"`, the agent can recover — e.g., ask for the right ID or retry with a normalized SKU.
- **Latency Reduction via Parallelism:** Independent lookups (weather + inventory + pricing) executed in parallel inside one `AIMessage` cut wall-clock latency by 2–3×.
- **Token & Accuracy Hygiene:** Clean, concise tool outputs keep prompts short and reduce hallucinated parsing errors.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`@tool` Decorator** | Wraps a Python function into a `StructuredTool` with auto-inferred JSON schema from type hints and docstring. |
| **`args_schema`** | Explicit Pydantic `BaseModel` defining validation rules, descriptions, enums, and bounds. |
| **Parallel Tool Calling** | Multiple tool call entries in a single `AIMessage.tool_calls` list, run concurrently by `ToolNode`. |
| **`handle_tool_errors`** | `ToolNode` parameter controlling whether exceptions become `ToolMessage(status="error")` (`True`, message string, or custom callable) or propagate (`False`). |
| **Idempotency** | Calling a tool twice with the same arguments produces the same result with no unintended duplicate side effects. |
| **Tool Surface Area** | Total number and complexity of tools bound to a model (fewer, sharper tools outperform dozens of overlapping ones). |

---

## 5. How It Works Internally

When `model` emits an `AIMessage` with two tool calls `[call_a, call_b]`:

1. `tools_condition` sees `len(last_msg.tool_calls) > 0` and routes to `"tools"`.
2. `ToolNode` fans out execution across `call_a` and `call_b` (using threads for sync tools or `asyncio.gather` for async tools).
3. For each call:
   - If the tool name is unknown → `ToolNode` emits an error `ToolMessage`.
   - If Pydantic schema validation fails → `ToolNode` emits an error `ToolMessage` describing the invalid field.
   - If the tool raises an exception and `handle_tool_errors` is enabled → `ToolNode` formats the error into `ToolMessage(content=..., tool_call_id=..., status="error")`.
   - Otherwise → `ToolNode` emits `ToolMessage(content=result, tool_call_id=...)`.
4. All `ToolMessage`s are appended to `state["messages"]` via `add_messages`, and execution loops back to `"agent"`.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> A["agent node<br/>LLM selects 0, 1, or N tools"]
    A --> D{"tools_condition"}
    D -- "0 calls" --> E(["END"])
    D -- "1..N calls" --> TN["ToolNode(handle_tool_errors=...)"]
    TN --> P1["Tool A (success -> ToolMessage)"]
    TN --> P2["Tool B (error -> status='error')"]
    P1 --> A
    P2 --> A
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Current APIs (`langgraph>=1.0.0`, `langchain>=1.0.0`)

| API | Key Parameters | Purpose |
| :--- | :--- | :--- |
| `@tool(args_schema=...)` | `args_schema`, `description`, `return_direct` | Creates a validated tool with rich schema metadata for the LLM. |
| `ToolNode(tools, *, handle_tool_errors=True)` | `tools`, `handle_tool_errors` (`bool \| str \| Callable`) | Executes single or parallel tool calls and turns errors into recoverable `ToolMessage`s. |
| `tools_condition` | `state`, `messages_key="messages"` | Standard router to `"tools"` or `END`. |
| `InjectedState` / `InjectedToolCallId` | Annotated params on tool functions | Passes runtime graph state or call ID to a tool **without** exposing them in the LLM JSON schema. |
| `create_agent(..., middleware=[ToolCallLimitMiddleware(...)])` | `model`, `tools`, `middleware` | High-level LangChain 1.x harness (replaces deprecated `langgraph.prebuilt.create_react_agent`). |

> **Deprecation Note:** `langgraph.prebuilt.create_react_agent` is deprecated in LangGraph v1. `ToolNode` and `tools_condition` are **stable** and **not** deprecated.

---

## 8. Syntax & Code Explanations

```python
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode

class InventoryInput(BaseModel):
    sku: str = Field(description="Uppercase catalog SKU, e.g. 'SKU-100'.")

@tool(args_schema=InventoryInput)
def check_inventory(sku: str) -> str:
    """Look up current warehouse stock count for an exact catalog SKU."""
    ...

def format_tool_error(exc: Exception) -> str:
    return f"Tool error ({type(exc).__name__}): {exc}. Please adjust inputs and retry."

tool_node = ToolNode(tools=[check_inventory], handle_tool_errors=format_tool_error)
```

Notice how `format_tool_error` converts Python exceptions into **actionable instructions** for the model instead of raw stack traces.

---

## 9. Step-by-Step Implementation

1. Define Pydantic `args_schema` models with concrete examples in `Field(description=...)`.
2. Separate **read-only** tools from **side-effecting** tools (so read tools can run freely while mutating tools require confirmation/guardrails).
3. Wrap tools in `ToolNode(tools, handle_tool_errors=custom_formatter)`.
4. Allow the model to emit **parallel tool calls** when lookups are independent.
5. Test **both** the happy path (parallel fan-out) and the failure path (bad SKU → error `ToolMessage` → corrected retry) offline.

---

## 10. Practical Examples

See [code/01_tool_using_agent.py](./code/01_tool_using_agent.py). It demonstrates two scenarios offline:
1. **Parallel Tool Dispatch:** One `AIMessage` calls `check_inventory` and `get_shipping_eta` simultaneously; `ToolNode` returns two `ToolMessage`s before the agent synthesizes the answer.
2. **Error Recovery:** The agent first calls `check_inventory` with a mistyped lowercase SKU (`"widget-pro"`), receives an actionable error `ToolMessage(status="error")` from `ToolNode(handle_tool_errors=...)`, corrects the SKU to `"SKU-PRO"`, retries, and completes cleanly.

---

## 11. Expected Output

*(Illustrative output — `langgraph` is not preinstalled in the audit environment; run locally with `langgraph>=1.0.0` and `langchain-core>=1.0.0` to reproduce.)*

```text
=== 1. Parallel Tool Calling ===
ToolMessages returned: 2 -> ['check_inventory', 'get_shipping_eta']
Final: Ready to ship: 12 units of SKU-PRO in stock; ETA 2 days to NY.

=== 2. Tool Error Recovery ===
Error observation: Tool error (ValueError): SKU 'widget-pro' not found. Use format 'SKU-PRO' or 'SKU-STD'.
ToolMessages returned: 2 -> ['check_inventory', 'check_inventory']
Final: Recovered after error: 12 units of SKU-PRO available.

All assertions passed.
```

---

## 12. Real-World Applications

- **E-commerce Support:** Simultaneously checking order status, warehouse stock, and carrier tracking in one turn.
- **DevOps Diagnostics:** Parallel queries across Prometheus metrics, error logs, and deploy history.
- **SQL & Code Agents:** Catching syntax/runtime errors as `ToolMessage` observations so the agent self-repairs the query or patch.
- **CRM Automation:** Strict Pydantic validation protecting write APIs from malformed phone numbers, dates, or currencies.

---

## 13. Advantages & Limitations

**Advantages**
- Parallel tool calls reduce latency without extra graph boilerplate.
- Graceful `handle_tool_errors` turns fragile exceptions into recoverable agent feedback.
- Strong schemas sharply reduce invalid tool invocations.

**Limitations**
- Too many tools (>15–20) degrade LLM tool-selection accuracy and bloat input tokens.
- Returning raw multi-kilobyte JSON payloads blows up context length.
- Automatic error retries can loop if the model lacks a retry cap.

---

## 14. Common Mistakes & Troubleshooting

1. **Letting exceptions crash the graph:** Setting `handle_tool_errors=False` on unreliable external APIs prevents self-correction.
2. **Returning raw stack traces to the model:** Wastes tokens and leaks internal paths/secrets. Return concise, sanitized messages.
3. **Exposing internal IDs (`user_id`, `tenant_id`) as LLM args:** Huge prompt-injection / authorization risk. Inject them via `InjectedState` or runtime context instead.
4. **Overlapping tool descriptions:** Having `search_docs`, `find_docs`, and `lookup_kb` causes erratic selection. Merge or sharpen their boundaries.
5. **Non-idempotent side-effect tools on retry:** Always include idempotency keys or approval gates before write actions.

---

## 15. Best Practices

- Keep tool responses **concise, curated, and deterministic** (summarize/truncate large lists).
- Use **`Literal` / enums** for finite string arguments (regions, statuses, currencies).
- Never trust LLM-provided authorization parameters — inject credentials and tenant IDs server-side.
- Separate **transient errors** ("rate limited, retry") from **permanent errors** ("permission denied, stop and explain").
- Cap tool calls per run (via state counter or `ToolCallLimitMiddleware`).

---

## 16. Comparison with Related Concepts

| Aspect | ReAct Basics (Lesson 02) | Tool-Using Hardening (Lesson 03) |
| :--- | :--- | :--- |
| **Focus** | Loop structure (reason → act → observe) | Tool contracts, parallelism, error recovery |
| **Failure Mode** | Uncaught exceptions / bad args | Handled as recoverable `ToolMessage(status="error")` |
| **Latency** | Often sequential 1-by-1 calls | Parallel fan-out in single `AIMessage` |
| **Security** | Minimal | Narrow schemas, `InjectedState`, allowlists |

---

## 17. Key Takeaways

1. Tool design (names, docstrings, Pydantic schemas, concise outputs) drives more real-world accuracy than prompt tweaking.
2. `ToolNode` executes parallel tool calls automatically and converts exceptions into recoverable `ToolMessage`s when `handle_tool_errors` is configured.
3. Never expose secrets, tenant IDs, or auth tokens as LLM-controlled tool arguments.
4. Always bound retries on failing tools so recovery cannot turn into an infinite loop.

---

## 18. Interview Questions & Answers

**Q1: How does `ToolNode(handle_tool_errors=...)` improve agent reliability?**
**A:** Instead of letting an exception abort the entire graph invocation, `ToolNode` catches the error, formats it into a `ToolMessage` with `status="error"` and the matching `tool_call_id`, and returns it to the agent node so the LLM can fix invalid arguments, choose an alternate tool, or explain the failure clearly.

**Q2: Why is passing `user_id` or `tenant_id` as a regular tool argument dangerous?**
**A:** Because a prompt injection or hallucination could cause the LLM to pass another customer's ID. Instead, pass security-sensitive values out-of-band using `InjectedState` or runtime context so they never appear in the model-visible JSON schema.

**Q3: How do you handle an LLM that returns 50 KB of JSON from a search tool?**
**A:** Filter, project only needed fields, paginate/truncate results inside the tool itself, and return a compact summary plus a cursor/ID if the model needs to inspect a specific item in detail.

**Q4: When should a tool error NOT be retried by the agent?**
**A:** On permanent errors such as authentication/authorization failures (401/403), invalid policy actions, or repeated identical failures. The error message should explicitly instruct the agent not to retry, backed by a hard retry/call limit in code.

**Q5: What is the difference between `return_direct=True` on a tool and normal tool execution?**
**A:** In standard loops, a tool's output returns to the LLM for synthesis. With `return_direct=True`, supported agent harnesses (like `create_agent`) can bypass the final LLM call and return the tool output directly — useful for exact deterministic outputs, receipts, or low-latency lookups.

---

## 19. Official Documentation & References

- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)

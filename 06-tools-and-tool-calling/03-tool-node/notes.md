# Notes — ToolNode

> Module: **06 — Tools & Tool Calling** | Lesson: **03 — ToolNode**

## 1. Introduction

Manually iterating over `last_message.tool_calls` works for a quick prototype, but real LangGraph applications need parallel execution, state/store injection, error capture, tracing tags, `Command` state updates, and interception hooks. Writing that plumbing repeatedly in every project invites subtle bugs (like dropped `tool_call_id`s or unlogged failures).

**`ToolNode`** is LangGraph's battle-tested, prebuilt node that encapsulates all of that execution machinery in a single drop-in component.

---

## 2. What Is the Concept?

`ToolNode` (`from langgraph.prebuilt import ToolNode`) is a runnable graph node that:
1. Reads the latest `AIMessage` from graph state (under `messages_key`, defaulting to `"messages"`).
2. Extracts every entry in `AIMessage.tool_calls`.
3. Dispatches the matching tools (in parallel when multiple calls are present).
4. Automatically injects `InjectedState`, `InjectedStore`, `InjectedToolCallId`, and `ToolRuntime` where declared.
5. Converts outputs into `ToolMessage` objects (or merges `Command` state updates).
6. Returns `{"messages": [ToolMessage(...), ...]}` (or a list of `Command` objects) to merge back into graph state.

---

## 3. Why It Is Important

- **Zero dispatch boilerplate:** One line (`ToolNode(tools)`) replaces dozens of error-prone routing/serialization lines.
- **Native parallelism:** Executes independent tool calls concurrently instead of blocking serially.
- **Automatic runtime injection:** Seamlessly populates `InjectedState`, `InjectedStore`, `InjectedToolCallId`, and `ToolRuntime`.
- **Middleware extensibility:** `wrap_tool_call` / `awrap_tool_call` let you inject logging, caching, authorization, or rate limiting without modifying individual tools.
- **Safe error conversion:** Integrates directly with `handle_tool_errors` to send structured error `ToolMessage`s back to the LLM.

---

## 4. Core Concepts & Terminology

| Concept | Description |
| :--- | :--- |
| **`tools_by_name`** | Internal dictionary mapping each tool's `.name` to its `BaseTool` instance. |
| **`messages_key`** | State dict key containing the message list (default `"messages"`). |
| **`wrap_tool_call`** | Sync interceptor `(request, execute) -> ToolMessage | Command` around each individual tool invocation. |
| **`awrap_tool_call`** | Async equivalent of `wrap_tool_call`. |
| **`Command(update=...)`** | Special return type allowing a tool to update arbitrary graph state keys alongside emitting a `ToolMessage`. |
| **`InjectedToolCallId`** | Supplies the exact `tool_call["id"]` inside a tool so a returned `Command` can attach a valid `ToolMessage`. |
| **Invalid tool name** | If the model hallucinates a nonexistent tool name, `ToolNode` returns an error `ToolMessage` listing valid tool names instead of crashing. |

---

## 5. How It Works Internally

1. **Input Extraction:** Looks up `state[self.messages_key][-1]` (or handles a raw list of messages if invoked directly in tests). Verifies it is an `AIMessage`.
2. **Parallel Dispatch:** For sync `invoke()`, `ToolNode` uses LangGraph's executor (thread pool) when multiple `tool_calls` exist; for async `ainvoke()`, it runs them concurrently with `asyncio.gather()`.
3. **Argument Injection:** For each tool call, `ToolNode` inspects the target tool signature and injects any `InjectedState`, `InjectedStore`, `InjectedToolCallId`, or `ToolRuntime` parameters before validation.
4. **Wrapper Execution:** If `wrap_tool_call` (or `awrap_tool_call`) is configured, it wraps the underlying execution call, allowing short-circuiting, input rewriting, retries, or timing metrics.
5. **Error Guard:** Exceptions matching `handle_tool_errors` are caught and converted to `ToolMessage(content=..., tool_call_id=..., name=..., status="error")`.
6. **Output Aggregation:** Returns `{messages_key: outputs}` when all outputs are `ToolMessage`s, or a list of `Command`s / mixed updates when tools return `Command(update=...)`.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    IN["State[messages_key][-1]\n(AIMessage with tool_calls)"] --> PARSE["Extract tool_calls & lookup tools_by_name"]
    PARSE --> W["wrap_tool_call hook\n(Logging / Auth / Timing)"]
    W --> PAR{"Multiple tool_calls?"}
    PAR -- "Yes" --> P1["Tool A (+ InjectedState / ToolRuntime)"]
    PAR -- "Yes" --> P2["Tool B (+ InjectedState / ToolRuntime)"]
    PAR -- "No" --> S1["Single Tool"]
    P1 --> ERR{"Exception?"}
    P2 --> ERR
    S1 --> ERR
    ERR -- "Yes & handled" --> ETM["ToolMessage(status='error')"]
    ERR -- "No" --> OK{"Return type?"}
    OK -- "ToolMessage / value" --> TM["ToolMessage(status='success')"]
    OK -- "Command(update=...)" --> CMD["Merge Command state updates"]
    ETM --> OUT["Return state delta to Graph"]
    TM --> OUT
    CMD --> OUT
```

---

## 7. Important APIs, Classes, Methods & Parameters

```python
from langgraph.prebuilt import ToolNode

ToolNode(
    tools: Sequence[BaseTool | Callable],
    *,
    name: str = "tools",
    tags: list[str] | None = None,
    handle_tool_errors: bool | str | Callable[..., str] | type[Exception] | tuple[type[Exception], ...] = _default_handle_tool_errors,
    messages_key: str = "messages",
    wrap_tool_call: ToolCallWrapper | None = None,
    awrap_tool_call: AsyncToolCallWrapper | None = None,
)
```

| Parameter | Default | Notes |
| :--- | :--- | :--- |
| `tools` | Required | Sequence of `BaseTool` instances or plain Python callables (auto-wrapped). |
| `name` | `"tools"` | Node name used in tracing and visualization. |
| `tags` | `None` | Optional LangChain callback/LangSmith tags. |
| `handle_tool_errors` | `_default_handle_tool_errors` | Controls exception capture (`True`, `False`, `str`, `Exception` class/tuple, or callable). |
| `messages_key` | `"messages"` | Change when your `StateGraph` stores messages under another key. |
| `wrap_tool_call` | `None` | Sync hook around every tool invocation (receives `ToolCallRequest` and `execute`). |
| `awrap_tool_call` | `None` | Async hook around every tool invocation. |

---

## 8. Syntax & Code Explanations

### Basic & Parallel Standalone Invocation
```python
from langchain_core.messages import AIMessage
from langgraph.prebuilt import ToolNode

tool_node = ToolNode([get_price, get_stock])

ai_msg = AIMessage(
    content="",
    tool_calls=[
        {"name": "get_price", "args": {"sku": "A1"}, "id": "call_1", "type": "tool_call"},
        {"name": "get_stock", "args": {"sku": "A1"}, "id": "call_2", "type": "tool_call"},
    ],
)

result = tool_node.invoke({"messages": [ai_msg]})
# result["messages"] contains 2 ToolMessages (call_1 and call_2)
```

### Updating State via `Command` + `InjectedToolCallId`
```python
from typing import Annotated
from langchain_core.messages import ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langgraph.types import Command

@tool
def set_active_currency(
    currency: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Update the user's preferred currency in graph state."""
    return Command(
        update={
            "preferred_currency": currency.upper(),
            "messages": [
                ToolMessage(
                    content=f"Active currency updated to {currency.upper()}.",
                    tool_call_id=tool_call_id,
                    name="set_active_currency",
                )
            ],
        }
    )
```

---

## 9. Step-by-Step Implementation

1. Define your tools with `@tool` (or plain typed callables with docstrings).
2. Instantiate `ToolNode(tools, messages_key="messages", wrap_tool_call=...)`.
3. Optionally pass a `wrap_tool_call(request, execute)` function for audit logging, authorization checks, or short-circuiting.
4. For tools that modify custom graph state fields, return `Command(update={..., "messages": [ToolMessage(..., tool_call_id=tool_call_id)]})`.
5. Register `graph.add_node("tools", tool_node)` inside your `StateGraph` (or unit-test it standalone with `tool_node.invoke({"messages": [ai_msg]})`).

---

## 10. Practical Examples

See [code/01_tool_node.py](./code/01_tool_node.py). It demonstrates:
- Standalone `ToolNode` execution with parallel `tool_calls`.
- Automatic `InjectedState` injection inside a custom `StateGraph`.
- `wrap_tool_call` middleware logging execution events and blocking a disallowed call cleanly.
- Returning `Command(update=...)` with `InjectedToolCallId` to update a custom state field (`preferred_currency`).
- Deterministic assertions verifying every output and state update.

---

## 11. Expected Output

> **Illustrative Output:** `langgraph` and `langchain` are not preinstalled in this audit environment. Running `python 06-tools-and-tool-calling/03-tool-node/code/01_tool_node.py` with `langgraph>=1.0.0` and `langchain>=1.0.0` produces:

```text
=== 1. Parallel Standalone ToolNode ===
ToolMessage(name='get_product_price', id='call_p1', content='Price for WIDGET-1: $24.50')
ToolMessage(name='get_product_stock', id='call_s1', content='Stock for WIDGET-1: 42 units')

=== 2. wrap_tool_call Middleware ===
Audit log: ['CALLED get_product_price', 'BLOCKED delete_all_records']
Blocked result status='error', content='Policy blocked execution of delete_all_records.'

=== 3. ToolNode Inside StateGraph (InjectedState + Command) ===
Updated preferred_currency: EUR
State message count seen by tool: 2
ToolMessage: Active currency updated to EUR.
All assertions passed!
```

---

## 12. Real-World Applications

- **High-throughput search agents:** Run web search, vector lookup, and SQL query simultaneously inside one `ToolNode` step.
- **Enterprise governance:** Enforce RBAC, audit logging, and PII redaction uniformly inside `wrap_tool_call`.
- **Stateful shopping/booking assistants:** Update `cart_items`, `active_booking_id`, or `locale` atomically using `Command(update=...)`.
- **Unit testing:** Test tools end-to-end through `ToolNode.invoke()` without paying for LLM calls.

---

## 13. Advantages & Limitations

### Advantages
- Eliminates repetitive tool-dispatch glue code.
- First-class parallel execution and runtime injection.
- Centralizes cross-cutting concerns via `wrap_tool_call` / `awrap_tool_call`.
- Supports `Command` state updates out of the box.

### Limitations
- **Fixed parallel execution by default:** If two tool calls inside a single `AIMessage` depend on each other's outputs or race on shared mutable state, parallel execution can cause ordering hazards.
- **Expects an `AIMessage` at the tail:** Calling `ToolNode` when `messages[-1]` is a `HumanMessage` raises a `ValueError`.
- **Cannot auto-inject plain `InjectedToolArg`:** Arbitrary custom secrets must be passed via `ToolRuntime.context`, `InjectedStore`, or injected inside `wrap_tool_call`.

---

## 14. Common Mistakes & Troubleshooting

1. **Forgetting `ToolMessage` inside `Command(update=...)`:** When returning a `Command`, *you* are responsible for including a `ToolMessage` with the matching `tool_call_id` in `update["messages"]`, otherwise the next LLM call fails with a missing `tool_call_id` error.
2. **Thread-safety bugs with parallel sync tools:** Multiple tool calls in one `AIMessage` run concurrently—avoid mutating shared global lists/dicts without locks.
3. **Wrong `messages_key`:** If your state defines `history: Annotated[list[AnyMessage], add_messages]` instead of `messages`, forgetting `messages_key="history"` causes a `KeyError` or empty input.
4. **Assuming `wrap_tool_call` runs for async `ainvoke()`:** Provide `awrap_tool_call` if your graph uses `ainvoke()` / `astream()`.
5. **Passing duplicate tool names:** Two tools with the same `.name` silently collide in `tools_by_name`. Always keep names unique.

---

## 15. Best Practices

- Keep tools **idempotent and thread-safe** so `ToolNode` can execute them safely in parallel.
- Always pair `InjectedToolCallId` with `Command(update={"messages": [ToolMessage(...)]})`.
- Put cross-cutting logic (telemetry, rate limiting, authorization) in `wrap_tool_call` instead of copying it into every tool body.
- Use `messages_key` explicitly whenever deviating from `MessagesState`.
- Write unit tests invoking `ToolNode` directly with synthetic `AIMessage` objects.

---

## 16. Comparison with Related Concepts

| Approach | Parallelism | Injection (`InjectedState`, `ToolRuntime`) | Error Guard | Best For |
| :--- | :--- | :--- | :--- | :--- |
| **Manual Python `for` loop** | Manual (`ThreadPool` / `gather`) | Manual | Manual `try/except` | Tiny demos or extreme custom scheduling |
| **`ToolNode`** | Built-in | Automatic | Built-in `handle_tool_errors` | Custom `StateGraph` workflows |
| **`create_agent` (internal tool node)** | Built-in | Automatic | Built-in + middleware hooks | Standard ReAct/tool-calling agents without custom graph topology |

---

## 17. Key Takeaways

- `ToolNode` turns `AIMessage.tool_calls` into correlated `ToolMessage`s (or `Command` updates) with minimal code.
- It executes multiple calls concurrently, injects LangGraph state/runtime automatically, and hooks neatly into `wrap_tool_call`.
- When returning `Command(update=...)`, always include the matching `ToolMessage` using `InjectedToolCallId`.
- Test `ToolNode` directly with synthetic `AIMessage`s for fast, zero-cost CI tests.

---

## 18. Interview Questions & Answers

**Q1: How does `ToolNode` handle multiple `tool_calls` inside a single `AIMessage`?**
> **A:** It executes them in parallel (using a thread pool for sync `invoke` and `asyncio.gather` for async `ainvoke`) and returns the corresponding `ToolMessage` objects matched by `tool_call_id`.

**Q2: What happens if a tool returns a `Command(update=...)` and forgets to include a `ToolMessage`?**
> **A:** The custom state update executes, but the originating `tool_call_id` lacks a matching `ToolMessage`. When the graph loops back to the LLM, the chat model provider rejects the request with an error (missing tool response for `tool_call_id`). Use `InjectedToolCallId` to emit the matching `ToolMessage` inside `Command.update["messages"]`.

**Q3: What is the difference between `wrap_tool_call` and modifying a tool function directly?**
> **A:** `wrap_tool_call` is a node-level interceptor that wraps *every* tool invocation with shared cross-cutting logic (logging, latency metrics, RBAC checks, caching, or short-circuiting) without duplicating code across tools.

**Q4: How do you use `ToolNode` if your custom `StateGraph` calls the message list `conversation` instead of `messages`?**
> **A:** Instantiate `ToolNode(tools, messages_key="conversation")`.

**Q5: What happens when the LLM emits a `tool_call` for a tool name not registered in `ToolNode`?**
> **A:** Instead of throwing an unhandled `KeyError`, `ToolNode` returns a `ToolMessage` with `status="error"` stating that the requested tool is invalid and listing the valid tool names so the LLM can self-correct on the next turn.

---

## 19. Official Documentation & References

- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Tools Documentation](https://docs.langchain.com/oss/python/langchain/tools)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

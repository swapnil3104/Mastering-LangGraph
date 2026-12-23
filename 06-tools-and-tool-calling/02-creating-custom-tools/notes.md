# Notes — Creating Custom Tools

> Module: **06 — Tools & Tool Calling** | Lesson: **02 — Creating Custom Tools**

## 1. Introduction

Great agent behavior is rarely achieved by endlessly tweaking system prompts—it is achieved by **designing crisp, unambiguous, secure tools**. If a tool exposes vague parameters, accepts unvalidated strings, or lets the LLM supply sensitive fields like `user_id` or `api_key`, even frontier models will misfire or create security vulnerabilities.

This lesson shows every pattern for authoring production-quality custom tools in LangChain/LangGraph `>=1.0.0`.

---

## 2. What Is the Concept?

**Custom tool creation** is the discipline of turning Python business logic into schema-validated, context-aware `BaseTool` objects while controlling **exactly** what the LLM sees (via `args_schema`) and what your runtime injects privately (via `InjectedToolArg`, `InjectedState`, and `ToolRuntime`).

---

## 3. Why It Is Important

- **Input validation at the boundary:** Pydantic rejects negative quantities, unknown enums, or invalid IDs before your database/API code runs.
- **Security by construction (zero prompt injection of tenant IDs):** If `user_id` is not in the JSON Schema exposed to the LLM, a prompt injection *cannot* trick the model into querying another user's records.
- **Clean separation of concerns:** `content_and_artifact` keeps LLM context concise while forwarding rich data structures to your UI or downstream nodes.
- **Reusability:** `StructuredTool.from_function()` wraps legacy functions or async/sync pairs cleanly without modifying the original library code.

---

## 4. Core Concepts & Terminology

| API / Pattern | Purpose |
| :--- | :--- |
| **`@tool`** | Fastest way to define a tool from a function signature and docstring. |
| **`args_schema`** | Pydantic `BaseModel` defining types, bounds (`gt`, `le`), defaults, enums, and descriptions. |
| **`StructuredTool.from_function()`** | Programmatic constructor supporting separate `func` (sync) and `coroutine` (async) implementations. |
| **`InjectedToolArg`** | Typing annotation (`Annotated[str, InjectedToolArg]`) that **excludes** a parameter from the LLM JSON Schema so your code supplies it. |
| **`InjectedState`** | LangGraph annotation (`Annotated[dict, InjectedState]` or `InjectedState("messages")`) auto-populated by `ToolNode` with current graph state. |
| **`ToolRuntime`** | LangChain/LangGraph 1.0 runtime parameter (`runtime: ToolRuntime`) giving tools typed access to `state`, `context`, `store`, `config`, and `stream_writer`—hidden from the LLM schema. |
| **`response_format`** | `"content"` (default) or `"content_and_artifact"` returning `(llm_text, app_artifact)`. |
| **`return_direct`** | Hints agent loops to return the tool output immediately without another LLM turn. |

---

## 5. How It Works Internally

When LangChain builds a tool's **LLM-facing schema** (`.tool_call_schema`), it inspects the function signature or `args_schema` and **strips out**:
- Parameters annotated with `InjectedToolArg`
- Parameters annotated with `InjectedState` / `InjectedStore` / `InjectedToolCallId`
- Parameters typed as `ToolRuntime`

Therefore:
- `tool.args_schema` (internal validation schema) knows about every parameter.
- `tool.tool_call_schema` (the JSON Schema sent to the LLM via `bind_tools`) **omits** injected parameters so the model never sees or fills them.
- When `ToolNode` executes the tool, it merges the LLM's `args` with the runtime-injected values (`state`, `context`, `store`, `tool_call_id`).

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TB
    subgraph LLM_View["LLM-Visible Schema (tool_call_schema)"]
        A["query: str"]
        B["limit: int (1..20)"]
    end

    subgraph Runtime_Injected["Hidden from LLM (Runtime Injection)"]
        C["user_id: ToolRuntime.context"]
        D["messages: InjectedState"]
        E["api_token: InjectedToolArg"]
    end

    LLM_View --> FN["Custom Tool Execution"]
    Runtime_Injected --> FN
    FN --> OUT1["content (str) -> Sent back to LLM"]
    FN --> OUT2["artifact (Any) -> Stored on ToolMessage.artifact"]
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Three Ways to Create Tools
1. **`@tool` decorator** — best default for new functions.
2. **`StructuredTool.from_function(func=..., coroutine=..., name=..., description=..., args_schema=..., response_format=...)`** — best for wrapping existing functions, dynamic generation, or dual sync/async functions.
3. **Subclassing `BaseTool`** — best when a tool holds heavy reusable state (DB pools, precompiled regexes, SDK clients) with `_run()` and `_arun()`.

### Injection Imports (`>=1.0.0`)
- `from langchain_core.tools import tool, StructuredTool, BaseTool, InjectedToolArg, InjectedToolCallId`
- `from langgraph.prebuilt import InjectedState, InjectedStore, ToolRuntime` *(Note: `ToolRuntime` can also be imported from `langchain.tools` in LangChain 1.0+.)*

### Key `args_schema` Validation Features (Pydantic v2)
- `Field(description="...")` — explains exact format/semantics to the LLM.
- `gt`, `ge`, `lt`, `le` — numeric bounds (e.g., `quantity: int = Field(ge=1, le=100)`).
- `pattern="..."` — regex constraints (e.g., SKU or ISO date strings).
- `Literal["a", "b"]` or `Enum` — strict allowed value sets.
- `@field_validator` — cross-format checks and normalization.

---

## 8. Syntax & Code Explanations

```python
from typing import Annotated, Literal
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolArg
from langgraph.prebuilt import InjectedState, ToolRuntime

class OrderSearchInput(BaseModel):
    status: Literal["open", "shipped", "delivered"] = Field(
        description="Filter orders by fulfillment status."
    )
    limit: int = Field(default=5, ge=1, le=20, description="Maximum orders to return.")

@tool(args_schema=OrderSearchInput)
def search_orders(
    status: Literal["open", "shipped", "delivered"],
    limit: int = 5,
) -> str:
    """Search orders for the customer support view."""
    return f"Found up to {limit} {status} orders."

@tool(response_format="content_and_artifact")
def fetch_invoice_summary(
    invoice_id: str,
    api_key: Annotated[str, InjectedToolArg],
) -> tuple[str, dict]:
    """Retrieve a concise invoice summary for a customer invoice ID."""
    raw = {"id": invoice_id, "total": 149.50, "items": ["Pro Plan", "Addon"]}
    summary = f"Invoice {invoice_id}: $149.50 (2 line items)."
    return summary, raw
```

And with LangGraph's `ToolRuntime` (auto-injected by `ToolNode` / `create_agent`):

```python
@tool
def get_account_tier(runtime: ToolRuntime) -> str:
    """Return the authenticated user's subscription tier."""
    user_id = runtime.context["user_id"]
    msg_count = len(runtime.state.get("messages", []))
    return f"User {user_id} is on tier Pro (messages seen: {msg_count})."
```

---

## 9. Step-by-Step Implementation

1. Define a Pydantic `BaseModel` describing **only** the arguments the LLM should reason over.
2. Add tight constraints (`Literal`, `ge`/`le`, `pattern`) and clear `Field(description=...)` text.
3. Choose `@tool` (new function), `StructuredTool.from_function()` (existing/dynamic function), or `BaseTool` subclass (stateful resource holder).
4. Mark any secret, tenant ID, or internal dependency with `InjectedToolArg`, `InjectedState`, or `ToolRuntime`.
5. Inspect `tool.tool_call_schema.model_json_schema()["properties"]` and **assert** that secret/internal parameters do NOT appear.
6. Use `response_format="content_and_artifact"` whenever downstream code needs structured raw records without polluting LLM tokens.

---

## 10. Practical Examples

See [code/01_creating_custom_tools.py](./code/01_creating_custom_tools.py) for a complete offline script demonstrating:
- `@tool(args_schema=...)` with Pydantic v2 numeric and `Literal` validation.
- `StructuredTool.from_function()` wrapping a plain utility function.
- `InjectedToolArg` hiding `tenant_id` from `tool_call_schema`.
- `InjectedState` and `ToolRuntime` signature declarations + schema-hiding assertions.
- `response_format="content_and_artifact"` producing both `content` and `artifact` on `ToolMessage`.

---

## 11. Expected Output

> **Illustrative Output:** `langgraph` and `langchain` are not preinstalled in this audit environment. Running `python 06-tools-and-tool-calling/02-creating-custom-tools/code/01_creating_custom_tools.py` with `langgraph>=1.0.0`, `langchain>=1.0.0`, and `pydantic>=2.0.0` produces:

```text
=== Validated Order Quote ===
Quoted 3x 'PRO-PLAN' (total: $147.00, tier: standard)

=== StructuredTool Calculation ===
BMI estimate: 22.86 (Normal)

=== Hidden Parameter Check (InjectedToolArg) ===
LLM-visible properties: ['query']
'tenant_id' hidden from LLM schema: True
Result: Tenant 'acme-corp' docs matching 'refund': 2 hits

=== Content & Artifact Tool ===
ToolMessage.content: 'Report for Q4: total revenue $12,400.00'
ToolMessage.artifact keys: ['quarter', 'total_revenue', 'rows']

=== ToolRuntime / InjectedState Schema Check ===
LLM-visible properties for get_recent_count: ['label']
All assertions passed!
```

---

## 12. Real-World Applications

- **Multi-tenant SaaS copilots:** Inject `tenant_id` and `user_role` via `ToolRuntime.context` to guarantee strict tenant isolation.
- **Data analytics agents:** Return a 2-sentence summary as `content` and the full chart dataframe/JSON rows as `artifact`.
- **Financial & e-commerce tools:** Enforce positive integer quantities, allowed currencies, and valid SKU regexes with Pydantic `args_schema`.
- **Legacy service wrapping:** Use `StructuredTool.from_function()` to expose existing SDK functions without altering upstream libraries.

---

## 13. Advantages & Limitations

### Advantages
- Dramatic reduction in prompt-injection blast radius when sensitive fields are injected rather than LLM-supplied.
- Self-documenting schemas prevent invalid inputs before expensive backend calls occur.
- `ToolRuntime` consolidates state, context, store, and streaming into one typed parameter.

### Limitations
- Overly strict Pydantic regexes can cause validation retry loops if the LLM isn't told the exact format in `Field(description=...)`.
- When invoking a tool with `InjectedToolArg` manually (outside `ToolNode`), *your* code must remember to supply the injected parameter.
- Subclassing `BaseTool` adds boilerplate compared to `@tool`.

---

## 14. Common Mistakes & Troubleshooting

1. **Forgetting to mark secrets with `InjectedToolArg`:** Putting `api_key: str` as a normal parameter exposes it to the LLM schema—and the LLM will hallucinate fake keys!
2. **Expecting `InjectedToolArg` to be auto-filled by `ToolNode`:** `ToolNode` automatically fills `InjectedState`, `InjectedStore`, `InjectedToolCallId`, and `ToolRuntime`—whereas generic `InjectedToolArg` is meant for *your* manual code or a custom node/wrapper.
3. **Mixing `InjectedState` and `ToolRuntime` redundantly:** Prefer `ToolRuntime` in new LangGraph/LangChain 1.0+ code when you need state + context + store together.
4. **Returning `(content, artifact)` without `response_format="content_and_artifact"`:** Without that flag, LangChain stringifies the entire tuple into `content`.
5. **Omitting `Field(description=...)` on constrained fields:** If `sku` requires `^[A-Z]{3}-\d{3}$`, explain `"Format: ABC-123"` in the description so the model gets it right on the first try.

---

## 15. Best Practices

- **Default to `@tool`**; escalate to `StructuredTool.from_function()` for wrapping existing functions or dynamic tool creation, and `BaseTool` subclassing for stateful clients.
- Always **assert in unit tests** that sensitive arguments are absent from `tool.tool_call_schema.model_json_schema()["properties"]`.
- Prefer **explicit `Literal[...]`** over free-form strings whenever the domain has a small finite set of options.
- Use **clear example values** inside `Field(description=...)`.
- Keep tool signatures shallow (typically 1–5 LLM-visible arguments).

---

## 16. Comparison with Related Concepts

| Feature | `InjectedToolArg` | `InjectedState` | `ToolRuntime` (`>=1.0.0`) |
| :--- | :--- | :--- | :--- |
| **Hidden from LLM schema?** | Yes | Yes | Yes |
| **Auto-injected by `ToolNode`?** | No (you inject manually or in wrapper) | Yes | Yes |
| **Provides graph state?** | Only if you pass it | Yes | Yes (`runtime.state`) |
| **Provides context / store / stream_writer?** | No | Use separate `InjectedStore` | Yes (all-in-one object) |

---

## 17. Key Takeaways

- Schema quality directly determines tool-calling reliability.
- Never let the LLM supply secrets, user IDs, or permissions—inject them via `ToolRuntime`, `InjectedState`, or `InjectedToolArg`.
- Always double-check `tool.tool_call_schema` (not just `tool.args_schema`) to verify what the LLM actually sees.
- Use `response_format="content_and_artifact"` to keep prompts small and UI payloads rich.

---

## 18. Interview Questions & Answers

**Q1: How do you prevent an LLM from spoofing another user's `user_id` when calling a tool?**
> **A:** Remove `user_id` from the LLM-visible schema by passing it through `ToolRuntime` (`runtime.context["user_id"]`), `InjectedState`, or `Annotated[str, InjectedToolArg]`. Because the field is stripped from `tool_call_schema`, the model cannot see or overwrite it.

**Q2: What is the difference between `tool.args_schema` and `tool.tool_call_schema`?**
> **A:** `args_schema` represents the full input signature including injected arguments for internal validation/invocation. `tool_call_schema` excludes injected parameters (`InjectedToolArg`, `InjectedState`, `InjectedStore`, `ToolRuntime`) and is the schema sent to the LLM via `bind_tools()`.

**Q3: When would you choose `StructuredTool.from_function()` over `@tool`?**
> **A:** When wrapping existing functions without modifying their source, generating tools dynamically from metadata/config, or pairing distinct synchronous (`func`) and asynchronous (`coroutine`) implementations under one tool name.

**Q4: How does `ToolRuntime` simplify tool signatures in LangGraph/LangChain 1.0+?**
> **A:** Instead of declaring separate `InjectedState`, `InjectedStore`, and `RunnableConfig` parameters, a single `runtime: ToolRuntime` parameter provides typed access to `state`, `context`, `store`, `config`, `stream_writer`, and `tool_call_id`—and is automatically stripped from the LLM schema.

**Q5: What happens if a tool returns `(summary, details)` without setting `response_format="content_and_artifact"`?**
> **A:** LangChain treats the tuple as normal `content` and serializes the entire structure (including bulky details) into the `ToolMessage.content` sent back to the LLM, inflating token usage and setting `ToolMessage.artifact` to `None`.

---

## 19. Official Documentation & References

- [LangChain Tools Documentation](https://docs.langchain.com/oss/python/langchain/tools)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Agents Documentation](https://docs.langchain.com/oss/python/langchain/agents)
- [LangChain Academy](https://academy.langchain.com/)

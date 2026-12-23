# Notes — Understanding Tools

> Module: **06 — Tools & Tool Calling** | Lesson: **01 — Understanding Tools**

## 1. Introduction

Modern chat models are remarkably capable at reasoning, planning, and summarizing, yet on their own they are **stateless text predictors** frozen at a training cutoff. They cannot check today's weather, query your company's PostgreSQL database, calculate exact compound interest without occasional arithmetic slips, or trigger a refund in Stripe.

**Tools and tool calling** (sometimes called *function calling*) solve this by giving a model a structured catalog of executable capabilities. Instead of guessing an answer or emitting fragile free-form text, the model outputs a structured request saying *which* tool to invoke and *with what JSON arguments*. Your application executes the real code and hands the result back to the model.

---

## 2. What Is the Concept?

A **tool** in LangChain/LangGraph is a Python callable wrapped with machine-readable metadata (`name`, `description`, `args_schema`) implementing the `BaseTool` interface.

**Tool calling** is a **two-party protocol**:
1. **Model side (Decision):** The LLM reads the conversation and bound tool JSON Schemas. If it needs external help, it returns an `AIMessage` containing a `tool_calls` list—it **never executes code itself**.
2. **Application side (Execution):** Your runtime (e.g., manual Python code or LangGraph's `ToolNode`) looks up the matching tool, validates arguments, runs the Python function, and appends a `ToolMessage` carrying the matching `tool_call_id`.

---

## 3. Why It Is Important

- **Grounds answers in real data:** Eliminates hallucinations for live, proprietary, or rapidly changing facts.
- **Deterministic computation:** Offloads math, parsing, sorting, and policy checks to exact code.
- **Actionability:** Allows workflows to create tickets, send notifications, or update records.
- **Provider portability:** LangChain normalizes provider-specific formats (OpenAI, Anthropic, Google Gemini, etc.) into a single `ToolCall` and `ToolMessage` contract.
- **Auditability & safety:** Because the LLM only *proposes* a call, your app can inspect, approve, rate-limit, or reject calls before running anything.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`BaseTool`** | Abstract base class defining `.name`, `.description`, `.args_schema`, `.invoke()`, and `.ainvoke()`. |
| **`@tool`** | Decorator converting a Python function into a `StructuredTool` (a subclass of `BaseTool`) using its name, docstring, and type hints. |
| **`args_schema`** | A Pydantic `BaseModel` (or JSON Schema dict) defining valid tool input parameters, types, defaults, and descriptions. |
| **`bind_tools(tools)`** | Method on `BaseChatModel` returning a new runnable with tool JSON Schemas attached to every model request. |
| **`ToolCall`** | Standardized dict inside `AIMessage.tool_calls`: `{"name": str, "args": dict, "id": str, "type": "tool_call"}`. |
| **`ToolMessage`** | Message carrying the tool's output back to the model, linked by `tool_call_id` to the originating `ToolCall["id"]`. |
| **`status`** | Field on `ToolMessage` (`"success"` or `"error"`) indicating whether execution succeeded. |
| **`artifact`** | Optional secondary payload on `ToolMessage` kept for application code (UI, charts, raw rows) without inflating LLM context when `response_format="content_and_artifact"`. |

---

## 5. How It Works Internally

1. **Schema Serialization:** When you call `llm.bind_tools([get_weather])`, LangChain converts each tool into a provider-compatible JSON Schema (via `convert_to_openai_tool` or provider-specific converters) containing `title`/`name`, `description`, `properties`, and `required`.
2. **Prompt Injection by Provider:** The LLM provider inserts those tool definitions into its internal system/tool specification channel alongside your `messages`.
3. **Structured Emission:** During decoding, the model decides between emitting assistant text or emitting structured tool-call tokens. LangChain parses those tokens into `AIMessage.tool_calls`.
4. **Correlation Check:** Every `ToolCall` receives a unique `id` (e.g., `call_abc123`). On the next LLM turn, providers **strictly require** that every `tool_call` in an `AIMessage` be followed immediately by a `ToolMessage` sharing that exact `tool_call_id`. Missing or mismatched IDs cause HTTP 400 API errors.
5. **Synthesis Turn:** Receiving the `ToolMessage`, the model reads the real output and either issues another tool call or generates the final user-facing `AIMessage` with `tool_calls=[]`.

---

## 6. Architecture & Execution Flow

```mermaid
sequenceDiagram
    actor User
    participant App as Application / LangGraph
    participant LLM as Chat Model (bind_tools)
    participant Tool as Python Tool (BaseTool)

    User->>App: HumanMessage("What is the weather in Tokyo?")
    App->>LLM: messages + tool JSON schemas
    Note over LLM: Model does NOT execute code.<br/>It only emits structured JSON.
    LLM-->>App: AIMessage(tool_calls=[{id: "call_1", name: "get_weather", args: {city: "Tokyo"}}])
    App->>Tool: tool.invoke({"city": "Tokyo"})
    Tool-->>App: "22°C, clear skies"
    App->>LLM: messages + AIMessage + ToolMessage(tool_call_id="call_1", content="22°C, clear skies")
    LLM-->>App: AIMessage(content="It is currently 22°C with clear skies in Tokyo.")
    App-->>User: Final answer
```

---

## 7. Important APIs, Classes, Methods & Parameters

### `@tool` (`langchain_core.tools.tool`)
- `name_or_callable`: Optional custom tool name string.
- `args_schema`: Optional Pydantic `BaseModel` subclass overriding inferred argument schema.
- `description`: Optional description overriding the function docstring.
- `return_direct`: If `True`, signals agent loops to return the tool output directly to the user without another LLM synthesis call.
- `response_format`: `"content"` (default) or `"content_and_artifact"` (tool returns `(content_for_llm, artifact_for_app)`).

### `BaseChatModel.bind_tools(tools, *, tool_choice=None, **kwargs)`
- `tools`: Sequence of `BaseTool`, Python callables, Pydantic classes, or JSON Schema dicts.
- `tool_choice`: Optional provider hint (`"auto"`, `"any"`, `"required"`, or a specific tool name string) forcing or guiding tool selection.

### `ToolMessage` (`langchain_core.messages.ToolMessage`)
- `content`: String or list of content blocks visible to the LLM.
- `tool_call_id`: **Required** string matching `ToolCall["id"]`.
- `name`: Optional tool name (recommended for readability and debugging).
- `status`: `"success"` or `"error"`.
- `artifact`: Optional arbitrary Python object hidden from the LLM prompt.

---

## 8. Syntax & Code Explanations

```python
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, ToolMessage

@tool
def get_weather(city: str, unit: str = "celsius") -> str:
    """Return the current weather summary for a given city.

    Args:
        city: Full city name, for example 'Tokyo' or 'London'.
        unit: Temperature unit, either 'celsius' or 'fahrenheit'.
    """
    return f"22 degrees {unit} and sunny in {city}"

# Inspect schema generated from signature + docstring
schema = get_weather.args_schema.model_json_schema()
print(get_weather.name)         # "get_weather"
print(get_weather.description)  # Docstring summary
print(schema["properties"])     # JSON Schema for city & unit
```

Why this works cleanly:
- **Type hints** (`city: str`, `unit: str = "celsius"`) drive JSON Schema `type` and `required` fields (`unit` becomes optional with default `"celsius"`).
- **Docstring** drives the semantic instructions the LLM uses to decide *when* to call the tool and *how* to populate arguments.

---

## 9. Step-by-Step Implementation

1. Define a deterministic Python function with explicit type hints and a clear docstring.
2. Decorate it with `@tool` from `langchain_core.tools`.
3. Inspect `.name`, `.description`, and `.args_schema.model_json_schema()` to verify the model sees unambiguous metadata.
4. Bind the tool list via `model_with_tools = llm.bind_tools([tool_a, tool_b])`.
5. Invoke `ai_msg = model_with_tools.invoke(messages)` and inspect `ai_msg.tool_calls`.
6. For each `tc` in `ai_msg.tool_calls`, invoke the corresponding tool with `tc["args"]` (or pass the full `ToolCall` dict to `tool.invoke(tc)` to receive a `ToolMessage` directly!).
7. Append the `ToolMessage(content=..., tool_call_id=tc["id"], name=tc["name"])` and re-invoke `model_with_tools`.

> **Pro Tip:** Passing the full `ToolCall` dict directly (`get_weather.invoke(tc)`) automatically constructs and returns a `ToolMessage` with the matching `tool_call_id` and `name`.

---

## 10. Practical Examples

See the complete offline script in [code/01_understanding_tools.py](./code/01_understanding_tools.py). It includes:
- A deterministic `OfflineToolChatModel(BaseChatModel)` implementing `bind_tools()` so zero API keys are needed.
- Two typed tools (`convert_currency`, `lookup_airport_code`).
- Schema introspection and verification of `required` vs optional fields.
- Both manual `ToolMessage` construction and `tool.invoke(tool_call)` shorthand.
- Strict `assert` checks verifying `tool_call_id` matching and final answer synthesis.

---

## 11. Expected Output

> **Illustrative Output:** `langgraph` and `langchain` are not preinstalled in this audit environment, so the output below illustrates what you will see when running `python 06-tools-and-tool-calling/01-understanding-tools/code/01_understanding_tools.py` with `langgraph>=1.0.0` and `langchain>=1.0.0`.

```text
=== Tool Schema Inspection ===
Tool name: lookup_airport_code
Description: Look up the IATA airport code for a supported city.
JSON Schema required: ['city']
JSON Schema properties: ['city']

=== Turn 1: Model emits tool_call ===
AIMessage.content: ''
AIMessage.tool_calls: [{'name': 'lookup_airport_code', 'args': {'city': 'Tokyo'}, 'id': 'call_airport_1', 'type': 'tool_call'}]

=== Tool Execution -> ToolMessage ===
ToolMessage(name='lookup_airport_code', tool_call_id='call_airport_1', status='success', content='HND / NRT')

=== Turn 2: Model synthesizes final answer ===
Final AIMessage: The main IATA airport codes for Tokyo are HND / NRT.
All assertions passed!
```

---

## 12. Real-World Applications

- **Customer support bots:** Look up order status, shipment tracking, and return eligibility from backend services.
- **Financial copilots:** Fetch real-time exchange rates and run exact fee calculations via Python tools.
- **Internal developer assistants:** Query CI status, Jira tickets, or service ownership catalogs.
- **RAG enhancements:** Treat vector search, SQL lookup, and web search as distinct callable tools.

---

## 13. Advantages & Limitations

### Advantages
- Decouples LLM reasoning from side effects and secret credentials.
- Strongly typed contracts reduce malformed inputs and downstream bugs.
- Works uniformly across chat model providers through `bind_tools()`.

### Limitations
- **Extra latency & token cost:** Each tool round-trip adds an extra LLM inference call and includes tool schemas in every request.
- **Non-determinism:** LLMs can still choose the wrong tool or hallucinate an argument value if descriptions are vague.
- **No automatic execution:** `bind_tools()` alone never executes functions—you need an executor loop (manual, `ToolNode`, or `create_agent`).

---

## 14. Common Mistakes & Troubleshooting

1. **Expecting `bind_tools()` to execute the tool:** Calling `llm.bind_tools([fn]).invoke(...)` returns an `AIMessage` with `tool_calls`, not the function result. Always execute `tool_calls` in your runtime.
2. **Missing or mismatched `tool_call_id`:** Creating a `ToolMessage` with a random ID or omitting it triggers HTTP 400 errors on OpenAI/Anthropic/Gemini APIs.
3. **Vague or missing docstrings:** A function decorated with `@tool` and no docstring fails (raises `ValueError` in LangChain) or gives the model no guidance on when to pick it.
4. **Calling `invoke(args)` vs `invoke(tool_call)` confusion:** `tool.invoke({"city": "Tokyo"})` returns the raw return value (`str`/`dict`); `tool.invoke(tc_dict)` returns a `ToolMessage`.
5. **Passing huge raw JSON back to the LLM:** Returning 500 KB payloads blows up token limits and degrades reasoning. Summarize or use `response_format="content_and_artifact"`.

---

## 15. Best Practices

- Write **action-oriented docstrings** explaining *when* to call the tool, *when not* to call it, and *what* it returns.
- Use **narrow Python types** (`Literal[...]`, `int`, `bool`) and explicit `Field(description=...)` constraints rather than untyped `dict`/`Any`.
- Always preserve the exact `tool_call_id` from `AIMessage.tool_calls` when building `ToolMessage`.
- Return **concise, model-readable text or compact JSON**; put bulky raw payloads in `artifact`.
- Keep read-only tools pure and side-effect-free so retries and parallel execution stay safe.

---

## 16. Comparison with Related Concepts

| Concept | Purpose | Executes Code? | Returns |
| :--- | :--- | :--- | :--- |
| **`with_structured_output()`** | Forces LLM output to match a single Pydantic schema (extraction/classification). | No | Parsed Pydantic object or dict |
| **`bind_tools()`** | Gives LLM 1..N optional/selectable capabilities to request during reasoning. | No | `AIMessage` with `tool_calls` |
| **`ToolNode`** | Prebuilt LangGraph node that runs requested `tool_calls` and emits `ToolMessage`s. | Yes | Dict with `messages: list[ToolMessage]` |
| **Function Calling (Raw API)** | Provider-specific JSON wire format (OpenAI/Anthropic/Google). | No | Provider-specific response payload |

---

## 17. Key Takeaways

- LLMs **request** tools; your application **executes** tools.
- Every tool needs a crisp `name`, action-oriented `description`, and typed `args_schema`.
- `AIMessage.tool_calls` and `ToolMessage.tool_call_id` form a strict 1-to-1 correlation contract.
- `tool.invoke(tool_call_dict)` is a clean shortcut that automatically returns a properly correlated `ToolMessage`.
- Tool schemas consume input tokens on every model call—keep descriptions crisp and schemas minimal.

---

## 18. Interview Questions & Answers

**Q1: Does an LLM execute a Python tool when you pass it to `llm.bind_tools()`?**
> **A:** No. `bind_tools()` only attaches JSON Schema definitions to the request sent to the model provider. The model outputs an `AIMessage` containing structured `tool_calls`. Your application (or a LangGraph `ToolNode`) executes the Python function and sends the result back in a `ToolMessage`.

**Q2: Why does `ToolMessage` require `tool_call_id`?**
> **A:** Modern models can issue multiple parallel tool calls in a single `AIMessage`. Each call has a unique `id`. Providers validate that every emitted `tool_call` is answered by a `ToolMessage` with the exact matching `tool_call_id` so the model knows which output belongs to which call.

**Q3: What is the difference between `tool.invoke(args)` and `tool.invoke(tool_call)`?**
> **A:** Passing only the arguments dict (e.g., `{"city": "Tokyo"}`) returns the tool's raw Python output (e.g., `"HND / NRT"`). Passing a full `ToolCall` dictionary (containing `name`, `args`, `id`, and `"type": "tool_call"`) returns a `ToolMessage` automatically populated with `content`, `name`, `tool_call_id`, and `status`.

**Q4: How do you return large UI data from a tool without wasting LLM context tokens?**
> **A:** Set `response_format="content_and_artifact"` on `@tool` and return a 2-tuple `(content, artifact)`. Only `content` is serialized into the prompt sent back to the LLM; `artifact` stays attached to `ToolMessage.artifact` for downstream graph nodes or frontend rendering.

**Q5: When should you choose `with_structured_output()` instead of `bind_tools()`?**
> **A:** Use `with_structured_output()` when you always want the LLM to produce a single typed data structure (e.g., entity extraction, routing classification, form parsing). Use `bind_tools()` when the model should decide *whether* and *which* external actions to call across one or more turns.

---

## 19. Official Documentation & References

- [LangChain Tools Documentation](https://docs.langchain.com/oss/python/langchain/tools)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)

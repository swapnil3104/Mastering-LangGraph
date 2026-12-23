# Notes — Structured Output

> Module: **05 — LLM Integration** | Lesson: **04 — Structured Output**

## 1. Introduction

Reliable agent workflows depend on clean contracts between LLM reasoning and deterministic Python code. Asking an LLM in prose to "reply only with valid JSON" breaks constantly (markdown code fences, trailing commas, hallucinated keys, wrong enum values). LangChain's `with_structured_output()` replaces brittle string parsing with native schema-constrained generation and automatic validation.

## 2. What Is the Concept

**Structured Output** binds a target schema (Pydantic v2 `BaseModel`, `TypedDict`, or JSON Schema dict) directly to a chat model so that calling `.invoke()` returns a validated Python object (or dict) instead of unstructured text inside an `AIMessage`.

With `include_raw=True`, it returns a dictionary containing:
- `"raw"`: the original `AIMessage` (including `usage_metadata` and `response_metadata`).
- `"parsed"`: the validated Pydantic/dict object (or `None` on failure).
- `"parsing_error"`: any `Exception` encountered during parsing/validation (or `None` on success).

## 3. Why It Is Important

- **Deterministic Graph Routing:** Conditional edges can safely read `state["ticket"].route` when `route: Literal["billing", "technical", "escalate"]`.
- **Fail-Fast Validation:** Pydantic v2 catches missing fields, out-of-range numbers, and invalid types immediately instead of corrupting downstream nodes or databases.
- **No Regex/Markdown Hacks:** Eliminates brittle `.strip("```json")` post-processing.
- **Full Observability:** `include_raw=True` lets you keep exact token accounting alongside strongly typed extraction.

## 4. Core Concepts & Terminology

| Term | Description |
| :--- | :--- |
| **`with_structured_output(schema)`** | Returns a Runnable wrapping the model to emit validated objects matching `schema`. |
| **`method="json_schema"`** | Uses provider-native structured outputs / constrained decoding (e.g., OpenAI strict JSON schema, Gemini `response_schema`). Highest guarantee. |
| **`method="function_calling"`** | Binds the schema as a tool/function call and extracts arguments. Works broadly across providers supporting tool calling. |
| **`method="json_mode"`** | Asks the model for valid JSON only (no server-side schema enforcement); you must still specify schema instructions in the prompt. |
| **`include_raw=True`** | Returns `{"raw": AIMessage, "parsed": ..., "parsing_error": ...}` instead of raising immediately or losing token metadata. |
| **Pydantic v2 `Field(description=...)`** | Inline documentation serialized into the JSON schema so the LLM knows exact field semantics. |

## 5. How It Works Internally

1. **Schema Conversion:** LangChain converts your Pydantic `BaseModel` (or `TypedDict`) into a standard JSON Schema dict, preserving field descriptions, types, enums, and required keys.
2. **Binding to Model:**
   - Under `json_schema`: sends the schema via provider-native response format / grammar-constrained decoding.
   - Under `function_calling`: attaches a single tool definition and forces `tool_choice` to that schema name.
   - Under `json_mode`: sets `response_format={"type": "json_object"}` and relies on prompt instructions.
3. **Decoding & Parsing:** The model produces structured JSON/tool-call arguments; LangChain's output parser parses and validates them with Pydantic v2 (`model_validate`).
4. **Return Value:** Returns the validated instance directly (or the `{raw, parsed, parsing_error}` bundle if `include_raw=True`).

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START(["START"]) --> TRIAGE["triage_node<br/>model.with_structured_output(TicketTriage, include_raw=True)"]
    TRIAGE --> OK{"parsing_error<br/>is None?"}
    OK -- "No" --> REPAIR["fallback_or_repair_node<br/>(Log raw error, retry or escalate)"]
    OK -- "Yes" --> ROUTE{"ticket.category"}
    ROUTE -- "billing" --> BILL["billing_node"]
    ROUTE -- "technical" --> TECH["technical_node"]
    ROUTE -- "escalate" --> ESC["human_escalation_node"]
    BILL --> END_NODE(["END"])
    TECH --> END_NODE
    ESC --> END_NODE
    REPAIR --> END_NODE
```

## 7. Important APIs, Classes, Methods, and Parameters

- `BaseChatModel.with_structured_output(schema, *, method=..., include_raw: bool = False, strict: bool | None = None)`
  - `schema`: `type[BaseModel]` (Pydantic v2), `TypedDict`, or JSON Schema `dict`.
  - `method`: `"json_schema"` (strict where supported), `"function_calling"` (broad default), or `"json_mode"`.
  - `strict=True`: Enforces strict schema adherence on supported providers (e.g., OpenAI requires all properties listed in `required` and `additionalProperties: false`).
  - `include_raw=True`: Essential for tracking `usage_metadata` and building safe repair edges.
- `pydantic.BaseModel`, `pydantic.Field` — Standard Python validation with rich descriptions and constraints (`ge`, `le`, `min_length`).

## 8. Syntax & Code Explanations

```python
from typing import Literal
from pydantic import BaseModel, Field

class TicketTriage(BaseModel):
    """Structured triage decision for incoming customer support requests."""

    category: Literal["billing", "technical", "escalate"] = Field(
        description="Primary team that should handle this request."
    )
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score 0..1.")
    summary: str = Field(description="One-sentence summary of the issue.")

structured_llm = model.with_structured_output(
    TicketTriage,
    method="json_schema",
    include_raw=True,
)
bundle = structured_llm.invoke(messages)

if bundle["parsing_error"] is not None:
    # Handle gracefully using bundle["raw"] for diagnostics
    ...
else:
    triage: TicketTriage = bundle["parsed"]
    usage = bundle["raw"].usage_metadata
```

Tip: Using `Literal[...]` inside Pydantic compiles to a strict JSON Schema `enum`, dramatically lowering hallucinated category names.

## 9. Step-by-Step Implementation

1. Define a concise Pydantic v2 schema with clear docstrings, `Literal` enums, and `Field(description=...)`.
2. Wrap the injected `BaseChatModel` with `.with_structured_output(Schema, include_raw=True)` (defaulting to `temperature=0.0`).
3. Inside the LangGraph node, check `bundle["parsing_error"]` before accessing `bundle["parsed"]`.
4. Store a **serializable dict** (e.g., `parsed.model_dump()`) or Pydantic model in graph state (remembering checkpointer compatibility!).
5. Route downstream conditional edges off validated `Literal` fields.
6. Unit test both the happy path AND the `parsing_error` fallback path offline.

## 10. Practical Examples

See [code/01_structured_output.py](./code/01_structured_output.py) for an offline-runnable LangGraph example featuring:

- A Pydantic v2 `TicketTriage` schema with `Literal` categories, bounded `confidence`, and `summary`.
- A deterministic `BaseChatModel` implementing `with_structured_output(..., include_raw=True)` (including a simulated malformed-output case triggering `parsing_error`).
- Conditional routing into `billing`, `technical`, `escalate`, or `repair_fallback` nodes.
- Extracting and asserting `usage_metadata` from `bundle["raw"]`.

## 11. Expected Output (Illustrative)

> *Note: `langgraph` is not preinstalled in this audit environment; illustrative output of running `python code/01_structured_output.py` with `langgraph>=1.0.0`, `langchain-core>=1.0.0`, and `pydantic>=2.0.0`.*

```text
=== Structured Output Offline Demo ===
Case 1 (billing)   : route=billing, confidence=0.94, tokens=31
Case 2 (technical) : route=technical, confidence=0.91, tokens=29
Case 3 (parse err) : route=repair_fallback, error=ValidationError caught safely
All assertions passed!
```

## 12. Real-World Applications

- **Support Ticket & Intent Routing:** Guaranteeing valid graph edge labels in multi-agent orchestrators.
- **Document & Invoice Extraction:** Pulling line items, totals, dates, and tax IDs into SQL/Postgres pipelines.
- **LLM-as-Judge Evaluation:** Returning structured `{score: int, passed: bool, rationale: str}` verdicts for automated regression suites.
- **Guardrail Classifiers:** Returning typed `{safe: bool, violation_category: str | None}` checks before executing tools.

## 13. Advantages & Limitations

### Advantages
- Eliminates brittle regex/JSON parsing code.
- Enforces schema invariants at generation time on supported providers.
- Integrates seamlessly with LangGraph conditional routing and token tracking (`include_raw=True`).

### Limitations
- **Semantic errors still happen:** A schema guarantees *valid shape*, not *factual accuracy* (e.g., an LLM can still emit `confidence=0.99` on a wrong answer).
- Complex recursive schemas, arbitrary `dict[str, Any]`, or huge unions fail or perform poorly on some providers' strict JSON-schema mode.
- Slightly higher latency on first request when providers compile a new grammar/schema cache.

## 14. Common Mistakes & Troubleshooting

- **Missing `include_raw=True`:** Silently drops `AIMessage.usage_metadata` and makes debugging validation errors harder.
- **Vague Field Names Without Descriptions:** Naming a field `flag: bool` instead of `needs_human_review: bool = Field(description="...")` leads to erratic model behavior.
- **Forgetting `temperature=0.0`:** Adds unnecessary variance to extraction and routing decisions.
- **Using Strict Mode with Unbounded `dict` Fields:** OpenAI strict JSON schema rejects open-ended dicts (`additionalProperties` must be `false`).
- **Storing Raw Exceptions in Graph State:** Store `str(parsing_error)` instead of the exception object so checkpoint serialization succeeds.

## 15. Best Practices

1. Always use `temperature=0.0` for structured extraction and routing.
2. Prefer **shallow schemas** with explicit `Literal` enums and clear `Field(description=...)`.
3. Include a `"reasoning"` field *before* `"category"` when accuracy matters (chain-of-thought inside JSON improves classification!).
4. Pass `include_raw=True` whenever you need token tracking or graceful error recovery.
5. Add a bounded repair loop (max 1–2 retries) feeding the validation error back to the model before escalating.

## 16. Comparison with Related Concepts

| Method | Schema Enforcement | Provider Support | Token Metadata |
| :--- | :--- | :--- | :--- |
| `method="json_schema"` (strict) | Grammar-constrained decoding | OpenAI, Gemini, newer Anthropic | Via `include_raw=True` |
| `method="function_calling"` | Tool-call argument schema | Very broad (most modern chat models) | Via `include_raw=True` |
| `method="json_mode"` | Valid JSON syntax only | Broad | Via `include_raw=True` |
| Legacy `PydanticOutputParser` | Prompt instructions only (fragile) | Any text model | Direct on `AIMessage` |

## 17. Key Takeaways

- `with_structured_output()` is the standard LangChain `>=1.0.0` pattern for typed LLM outputs.
- Use Pydantic v2 `BaseModel` + `Literal` enums + `Field(description=...)` for reliable graph routing.
- Combine `include_raw=True` with `parsing_error` checks to keep token tracking and prevent graph crashes.
- Schema validity ≠ factual truth — validate business rules separately!

## 18. Interview Questions & Answers

**Q1: How do `method="json_schema"`, `method="function_calling"`, and `method="json_mode"` differ?**
> `json_schema` uses provider-native constrained decoding so tokens violating the schema cannot be emitted. `function_calling` models the schema as a tool call and extracts its arguments (widely supported). `json_mode` only guarantees syntactically valid JSON; it does not enforce exact field names or types without prompt instructions and client-side validation.

**Q2: Why should you pass `include_raw=True` in production LangGraph nodes?**
> Without `include_raw=True`, `with_structured_output()` returns only the parsed object—you lose access to `AIMessage.usage_metadata` (for cost tracking) and `response_metadata`, and a validation error throws an exception instead of letting a conditional edge route cleanly to a repair/fallback node.

**Q3: Does strict structured output guarantee the extracted values are correct?**
> No. It guarantees *syntactic and structural validity* (types, required keys, enum values). It cannot prevent semantic mistakes like copying the wrong invoice subtotal or assigning the wrong priority label. Combine with deterministic sanity checks (e.g., `sum(line_items) == total`) and evals.

**Q4: Why does field ordering in a Pydantic schema sometimes improve classification accuracy?**
> Because LLMs generate tokens autoregressively left-to-right. Placing a short `rationale: str` field *before* `category: Literal[...]` lets the model reason briefly before committing to the final label token.

**Q5: Why should you store `str(err)` instead of `parsing_error` directly inside LangGraph state?**
> Exception objects are typically not JSON/msgpack serializable, which breaks LangGraph checkpointers and persistence layers. Convert errors to structured strings or dicts before returning them in a state update.

## 19. Official Documentation & References

- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output)
- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

# Notes — OpenAI Integration

> Module: **05 — LLM Integration** | Provider: **07.01 — OpenAI**

## 1. Introduction

OpenAI's chat models integrate tightly with LangChain `>=1.0.0` and LangGraph `>=1.0.0` via the standalone `langchain-openai` package. They support strict schema-constrained decoding, parallel tool calls, automatic prefix prompt caching, and streaming usage reporting—making them a strong default for production orchestration nodes.

## 2. What Is the Concept

Using `ChatOpenAI` (or `init_chat_model("openai:...")`) configures OpenAI's Chat Completions or Responses API behind LangChain's standard `BaseChatModel` interface so your LangGraph nodes remain vendor-neutral.

## 3. Why It Is Important

- **Strict Structured Output (`strict=True`):** Grammar-constrained JSON schema prevents missing keys or bad enum values in conditional graph routers.
- **Automatic Prompt Caching:** Identical static prefixes (system prompt + tool schemas + few-shot examples) are cached automatically, reducing latency and input token cost.
- **Reasoning vs Fast Families:** Pairing fast mini models (`gpt-4o-mini` / `gpt-4.1-mini`) with reasoning models (`o4-mini` / `o3`) gives strong cost-performance balance.

## 4. Core Concepts & Terminology

| Parameter / Field | Meaning |
| :--- | :--- |
| `OPENAI_API_KEY` | Standard environment variable read automatically by `ChatOpenAI`. |
| `max_retries` | Built-in SDK retry count (set to `0` or `1` when using LangGraph `RetryPolicy`!). |
| `timeout` | Per-request socket timeout in seconds. |
| `stream_usage=True` | Emits final `usage_metadata` chunk at the end of streaming responses. |
| `input_token_details["cache_read"]` | Number of prompt tokens served from OpenAI's prefix cache. |
| `output_token_details["reasoning"]` | Hidden reasoning tokens billed as output tokens on reasoning models. |

## 5. How It Works Internally

1. `init_chat_model("openai:gpt-4o-mini", ...)` imports `langchain_openai.ChatOpenAI`.
2. LangChain translates `BaseMessage` roles into OpenAI's JSON format (`system`, `user`, `assistant`, `tool`) and attaches JSON schemas/tools when bound.
3. OpenAI streams SSE chunks (or returns a full completion) with token usage details, which LangChain normalizes onto `AIMessage.usage_metadata`.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    NODE["LangGraph Node"] --> INIT["init_chat_model('openai:...') / ChatOpenAI"]
    INIT --> API["OpenAI API<br/>(Prefix Cache + Strict JSON Schema)"]
    API --> MSG["AIMessage<br/>(content, tool_calls, usage_metadata)"]
    MSG --> DETAIL["Inspect cache_read & reasoning tokens"]
    DETAIL --> STATE["Graph State Update"]
```

## 7. Important APIs, Classes, Methods, and Parameters

- `init_chat_model("openai:gpt-4o-mini", temperature=0.0, timeout=30, max_retries=1, stream_usage=True)`
- `from langchain_openai import ChatOpenAI`
  - `model`, `temperature`, `max_tokens` (or `max_completion_tokens`), `timeout`, `max_retries`, `stream_usage`, `reasoning` / `use_responses_api` (check installed `langchain-openai` version).
- `model.with_structured_output(Schema, method="json_schema", strict=True, include_raw=True)`

## 8. Syntax & Code Explanations

```python
# Live usage (requires pip install langchain-openai and OPENAI_API_KEY)
from langchain.chat_models import init_chat_model

llm = init_chat_model(
    "openai:gpt-4o-mini",
    temperature=0.0,
    timeout=30,
    max_retries=1,
    stream_usage=True,
)
# Read normalized cache/reasoning token details:
# usage = response.usage_metadata or {}
# cached = (usage.get("input_token_details") or {}).get("cache_read", 0)
```

## 9. Step-by-Step Implementation

1. Store `OPENAI_API_KEY` in environment variables or a secret manager (never commit to Git).
2. Centralize `ChatOpenAI` / `init_chat_model("openai:...")` creation inside your provider factory.
3. Put static instructions and tool definitions first in every prompt to maximize prefix cache hits.
4. Set `timeout` and keep `max_retries=0|1` when using LangGraph `RetryPolicy`.
5. Track `input_token_details.cache_read` and `output_token_details.reasoning` for accurate cost dashboards.

## 10. Practical Examples

See [code/01_openai.py](./code/01_openai.py) for an offline-runnable LangGraph example modeling OpenAI `usage_metadata` (including `cache_read` tokens) and strict-schema extraction.

## 11. Expected Output (Illustrative)

> *Note: `langgraph` is not preinstalled in this audit environment; illustrative output of running `python code/01_openai.py`.*

```text
=== OpenAI Integration Offline Demo ===
Model              : gpt-4o-mini (simulated)
Input tokens       : 120 (cache_read=80)
Output tokens      : 18
Effective savings  : prefix cache hit 66.7% of input tokens
Reply              : OpenAI ChatOpenAI supports strict JSON schemas and prompt caching.
All assertions passed!
```

## 12. Real-World Applications

- **High-Accuracy Tool Routing:** Agents calling multiple APIs with strict argument schemas.
- **Enterprise Document Extraction:** Strict Pydantic v2 schemas backed by `json_schema` mode.
- **Cost-Optimized Long Prompts:** Large static policy documents hitting automatic prefix caches.

## 13. Advantages & Limitations

### Advantages
- Best-in-class strict JSON schema & tool-calling maturity.
- Automatic prefix prompt caching with zero extra cache-management code.
- Clean separation of mini, standard, and reasoning model families.

### Limitations
- Cloud-only data egress (check Zero Data Retention / enterprise policies for sensitive data).
- Reasoning models restrict certain sampling kwargs (like `temperature`) and bill hidden reasoning tokens as output.
- Strict schema mode forbids unbounded `dict` (`additionalProperties` must be `false`) and requires all properties listed as `required`.

## 14. Common Mistakes & Troubleshooting

- **Using Legacy `langchain_openai.OpenAI`:** That wraps deprecated text completions instead of chat models—always use `ChatOpenAI` or `init_chat_model("openai:...")`.
- **Passing `temperature=0.0` to Reasoning Models:** Some reasoning-series models reject custom `temperature`; guard parameters by model family in your factory.
- **Dynamic Timestamps at the Top of System Prompts:** Busts OpenAI prefix caching on every single call.
- **Unbounded `RetryPolicy` × `max_retries`:** Multiplies HTTP calls on 429 errors.

## 15. Best Practices

1. Always import `ChatOpenAI` from `langchain_openai` (or initialize with `init_chat_model("openai:...")`).
2. Enable `stream_usage=True` so streaming nodes still report `usage_metadata`.
3. Keep static system prompts + tool schemas at the beginning of messages for cache hits.
4. Set `strict=True` only on shallow, fully-required Pydantic schemas.

## 16. Comparison with Related Concepts

- Compared to **Google Gemini**: OpenAI has slightly stricter schema tooling maturity; Gemini often offers larger context windows and competitive multimodal pricing.
- Compared to **Ollama**: OpenAI delivers much higher reasoning capability and strict schema fidelity, while Ollama guarantees 100% local privacy and zero per-token cost.

## 17. Key Takeaways

- Always use `ChatOpenAI` / `init_chat_model("openai:...")`, never legacy `OpenAI()`.
- Track `cache_read` and `reasoning` token breakdowns inside `usage_metadata`.
- Guard reasoning-model parameter differences inside your model factory.

## 18. Interview Questions & Answers

**Q1: How do you maximize OpenAI prompt caching hits inside a LangGraph agent?**
> Place static content—system instructions, policy docs, tool schemas, and few-shot examples—at the exact beginning of the prompt. Move volatile per-request values (timestamps, user IDs, retrieved chunks) to the end (e.g., inside the latest `HumanMessage`).

**Q2: What constraints does OpenAI `strict=True` JSON schema mode impose on Pydantic models?**
> Every property must appear in `required` (use `Optional[T]` = `anyOf: [T, null]` for nullable fields) and `additionalProperties` must be `false` (so arbitrary `dict[str, Any]` fields are rejected).

**Q3: Why should you inspect `output_token_details["reasoning"]` on reasoning models?**
> Reasoning models generate internal chain-of-thought tokens that don't appear in `AIMessage.content` but are billed as output tokens and count toward `max_completion_tokens`.

**Q4: Why set `max_retries=0` or `1` on `ChatOpenAI` when using LangGraph `RetryPolicy`?**
> To prevent multiplied retries (`SDK retries × RetryPolicy attempts`) that inflate latency and hammer rate limits during outages.

**Q5: How do you get `usage_metadata` while streaming tokens with OpenAI?**
> Pass `stream_usage=True` when constructing `ChatOpenAI` (or `init_chat_model("openai:...", stream_usage=True)`) so the final yielded `AIMessageChunk` carries normalized token counts.

## 19. Official Documentation & References

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)

# Notes — LLM Fundamentals

> Module: **05 — LLM Integration** | Lesson: **01 — LLM Fundamentals**

## 1. Introduction

Large Language Models (LLMs) are the reasoning components inside LangGraph nodes, yet many production bugs happen because developers treat them like deterministic database queries or stateful chat sessions. Understanding how an LLM processes tokens, respects context limits, samples outputs, and reports usage is essential for building reliable, cost-controlled agentic graphs.

## 2. What Is the Concept

**LLM Fundamentals** covers the runtime mechanics of transformer-based, autoregressive chat models when invoked programmatically from Python and orchestrated by LangGraph:

- **Tokenization:** Converting text into integer token IDs before inference and decoding generated IDs back into text.
- **Context Window:** The finite upper bound on total tokens (`input_tokens + output_tokens`) a model can attend to in a single forward pass.
- **Sampling Controls:** Parameters (`temperature`, `top_p`, `max_tokens`, `stop`, `seed`) that govern how the next token is drawn from the probability distribution.
- **Stateless Request/Response:** Each invocation receives the full conversation context it needs; the model retains nothing between API calls.
- **Usage & Finish Metadata:** Structured telemetry returned on `AIMessage` (`usage_metadata`, `response_metadata`) explaining how many tokens were consumed and why generation stopped.

## 3. Why It Is Important

- **Cost Control:** Output tokens typically cost 3x–5x more than input tokens. Unbounded prompts or missing `max_tokens` caps quickly blow up API spend.
- **Latency Predictability:** Time-to-first-token (TTFT) scales with input tokens (prefill phase), while total response time scales linearly with output tokens (decode phase).
- **Correctness in Graphs:** Setting `temperature=0` on classification/routing nodes reduces flaky branches; leaving high temperature causes intermittent schema or edge errors.
- **Preventing Silent Truncation:** Exceeding a context window causes API errors or silently drops critical instructions from system prompts or tool results.

## 4. Core Concepts & Terminology

| Term | Meaning | Graph Engineering Impact |
| :--- | :--- | :--- |
| **Token** | Subword unit (~3–4 English characters on average, more tokens for code/non-Latin scripts) | Drives billing, context checks, and prompt caching |
| **Context Window** | Maximum tokens across prompt + history + output generation | Must reserve headroom for output (`max_tokens`) |
| **Prefill vs Decode** | Prefill processes input tokens in parallel; decode emits output tokens one-by-one | Long inputs hurt TTFT; verbose outputs dominate wall time |
| **`temperature`** | Scales logits before softmax (`0.0` greedy/near-deterministic; `0.7–1.0` diverse) | Use `0.0` for extraction/routing; `0.5–0.8` for brainstorming |
| **`top_p`** | Nucleus sampling threshold (keeps smallest token set summing to probability `p`) | Adjust either `temperature` OR `top_p`, rarely both |
| **`max_tokens`** | Hard cap on generated output tokens | Prevents runaway generation and guards context limits |
| **`finish_reason`** | Why decoding stopped (`stop`, `length`, `tool_calls`, `content_filter`) | `length` signals truncated JSON or incomplete reasoning |
| **Chat Model vs Completion LLM** | Chat models accept role-tagged messages; legacy LLMs accept a raw string | Always use Chat Models (`BaseChatModel`) in LangGraph `>=1.0` |

## 5. How It Works Internally

When a LangGraph node invokes a chat model:

1. **Message Serialization:** LangChain converts `BaseMessage` objects (`SystemMessage`, `HumanMessage`, `AIMessage`, `ToolMessage`) into the provider's wire format and chat template tokens.
2. **Tokenization:** The provider's tokenizer (e.g., BPE/tiktoken or SentencePiece) encodes the formatted payload into token IDs.
3. **Budget Check:** The runtime verifies `input_tokens + max_output_tokens <= context_window` (and raises a context-length error if exceeded).
4. **Prefill Phase:** Transformer self-attention computes key-value (KV) caches across all input tokens in parallel.
5. **Autoregressive Decode Loop:** At each step, the model predicts a probability distribution over the vocabulary, applies `temperature` / `top_p` filtering, samples one token, appends it to the KV cache, and checks stop conditions (`EOS`, `stop` sequence, or `max_tokens`).
6. **Response Packaging:** The provider returns the decoded text, stop reason, and token counts; LangChain wraps them into an `AIMessage` with `usage_metadata` (`input_tokens`, `output_tokens`, `total_tokens`) and `response_metadata`.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    START(["START"]) --> PREP["prepare_prompt_node<br/>(Estimate tokens & reserve output budget)"]
    PREP --> CHECK{"Within Context<br/>Window?"}
    CHECK -- "Yes" --> INVOKE["llm_node<br/>(Stateless ChatModel.invoke with sampling params)"]
    CHECK -- "No" --> GUARD["budget_guard_node<br/>(Trim or return graceful warning)"]
    INVOKE --> TELEMETRY["record_usage_node<br/>(Read AIMessage.usage_metadata & finish_reason)"]
    GUARD --> END_NODE(["END"])
    TELEMETRY --> END_NODE
```

Notice that **LangGraph owns the state** (history, cumulative token counts, retry counts), while the **LLM call itself is completely stateless**.

## 7. Important APIs, Classes, Methods, and Parameters

- `langchain_core.language_models.chat_models.BaseChatModel` — Abstract base class for all modern chat models in LangChain `>=1.0.0`.
- `langchain_core.language_models.fake_chat_models.GenericFakeChatModel` — Built-in deterministic fake model for offline testing.
- `langchain.chat_models.init_chat_model(model, *, model_provider=None, temperature=..., max_tokens=..., timeout=..., max_retries=...)` — Unified factory across providers.
- `langchain_core.messages.AIMessage` — Standard model output carrying:
  - `.content: str | list[str | dict]`
  - `.usage_metadata: UsageMetadata | None` (`input_tokens`, `output_tokens`, `total_tokens`, optional `input_token_details` / `output_token_details`)
  - `.response_metadata: dict[str, Any]` (`model_name`, `finish_reason`, provider-specific fields)
- `langgraph.graph.StateGraph`, `START`, `END` — Graph construction primitives that persist state across stateless LLM nodes.

## 8. Syntax & Code Explanations

```python
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

messages = [
    SystemMessage(content="Answer concisely in one sentence."),
    HumanMessage(content="Why are LLM API calls stateless?"),
]

# Stateless call: the model sees ONLY the messages passed right now.
ai_msg: AIMessage = model.invoke(messages)

# Standardized token telemetry across providers (LangChain >=1.0)
usage = ai_msg.usage_metadata or {}
input_tokens = usage.get("input_tokens", 0)
output_tokens = usage.get("output_tokens", 0)
finish_reason = ai_msg.response_metadata.get("finish_reason", "unknown")
```

Key detail: `usage_metadata` uses **normalized keys** (`input_tokens`, `output_tokens`, `total_tokens`) regardless of whether the underlying provider calls them `prompt_tokens`/`completion_tokens` (OpenAI) or `prompt_token_count`/`candidates_token_count` (Gemini).

## 9. Step-by-Step Implementation

1. **Define Graph State** including `messages`, `context_limit`, `max_output_tokens`, `input_tokens`, `output_tokens`, `total_tokens`, and `finish_reason`.
2. **Add a Pre-Flight Budget Check Node** that estimates prompt tokens before calling the model (preventing wasted network calls).
3. **Configure Sampling Parameters per Node** (e.g., `temperature=0.0` for routing/extraction, higher for creative drafting).
4. **Invoke the Chat Model** inside a LangGraph node and return a partial state update containing the `AIMessage` plus extracted `usage_metadata`.
5. **Inspect `finish_reason`** downstream so truncated (`"length"`) outputs are detected and handled rather than blindly trusted.
6. **Verify Offline** using a deterministic `BaseChatModel` subclass before swapping in a real provider via `init_chat_model()`.

## 10. Practical Examples

See the complete, offline-runnable script in [code/01_llm_fundamentals.py](./code/01_llm_fundamentals.py). It demonstrates:

- Building a custom deterministic `BaseChatModel` that returns realistic `usage_metadata` and `response_metadata` (including simulating `finish_reason="length"` when `max_tokens` is tight).
- Estimating prompt tokens and reserving an output buffer inside a LangGraph `StateGraph`.
- Accumulating token usage across multiple sequential node calls (e.g., `classify_node` at `temperature=0.0` and `draft_node` at `temperature=0.6`).
- Switching cleanly to a real provider via `init_chat_model("openai:gpt-4o-mini", temperature=0.0)` when API keys are set.

## 11. Expected Output (Illustrative)

> *Note: `langgraph` is not preinstalled in this audit environment; the output below is illustrative of running `python code/01_llm_fundamentals.py` with `langgraph>=1.0.0` and `langchain-core>=1.0.0` installed.*

```text
=== LLM Fundamentals Offline Demo ===
Prompt estimated tokens : 38
Budget status           : ok (38 + 128 <= 4096)
Classification          : technical (temp=0.0, finish_reason=stop)
Draft response          : LLM APIs are stateless; LangGraph persists conversation state via checkpoints and graph state reducers.
Cumulative usage        : input=79, output=44, total=123
Truncated check         : finish_reason=length detected when max_tokens=8
All assertions passed!
```

## 12. Real-World Applications

- **Enterprise Token Accounting:** Summing `usage_metadata` per tenant/thread inside graph state to enforce monthly spend quotas.
- **Safety Caps in Autonomous Loops:** Detecting `finish_reason="length"` before parsing JSON outputs inside agentic pipelines.
- **Hybrid Parameter Tuning:** Using `temperature=0.0` in a query-rewriting node and `temperature=0.7` in a marketing-copy node within the same graph.

## 13. Advantages & Limitations

### Advantages
- Standardized `AIMessage` metadata across providers avoids vendor-specific parsing logic.
- Explicit token budgeting catches oversized prompts locally with zero API latency.
- Clear separation between stateless inference and stateful graph persistence simplifies testing and replay.

### Limitations
- Rough character-based estimators (`len(text) // 4`) diverge from real tokenizers on JSON, code, CJK text, and special tokens.
- Even `temperature=0.0` is not strictly bitwise deterministic on hosted GPUs (floating-point batching differences).
- `usage_metadata` may be omitted on incomplete streaming runs unless `stream_usage=True` or provider-equivalent is enabled.

## 14. Common Mistakes & Troubleshooting

- **Confusing LLM Context with App Memory:** Calling `model.invoke([HumanMessage("What is my name?")])` without passing prior messages always forgets previous turns.
- **Ignoring Output Reserve:** Checking `input_tokens <= context_window` without reserving `max_tokens` causes mid-generation truncation or HTTP 400 errors.
- **Parsing Truncated JSON:** Blindly calling `json.loads()` when `finish_reason == "length"` throws cryptic decode errors.
- **Using Both `temperature` and `top_p`:** Tuning both simultaneously makes output behavior hard to predict and reproduce.
- **Hardcoding Old Completion Wrappers:** Using `OpenAI()` text completions instead of `ChatOpenAI()` breaks role separation and tool calling.

## 15. Best Practices

1. Default every analytical, routing, extraction, and tool-calling node to `temperature=0.0`.
2. Always set explicit `max_tokens` and `timeout` limits in production.
3. Reserve at least 15–25% of the context window for reasoning/output tokens.
4. Read `AIMessage.usage_metadata` (normalized) rather than vendor-specific keys inside `response_metadata`.
5. Log `model_name`, `finish_reason`, `input_tokens`, and `output_tokens` on every node execution for observability.

## 16. Comparison with Related Concepts

| Concept | Legacy Completion LLM (`BaseLLM`) | Modern Chat Model (`BaseChatModel`) |
| :--- | :--- | :--- |
| Input format | Single raw string | Structured list of role-tagged messages |
| System instructions | Manually concatenated text | First-class `SystemMessage` role |
| Tool calling / Structured output | Fragile prompt parsing | Native schema & tool-call support |
| LangChain `>=1.0` status | Legacy / rare specialized uses | **Recommended default** |

## 17. Key Takeaways

- LLMs are stateless autoregressive token engines; LangGraph supplies state, memory, and control flow.
- Tokens govern both **cost** and **latency** (with output tokens dominating decode time and cost).
- Always check `finish_reason` and track `usage_metadata` on every node invocation.
- Tune `temperature` and `max_tokens` per node role rather than using one global config for the whole graph.

## 18. Interview Questions & Answers

**Q1: Why are chat model calls described as stateless, and how does LangGraph create multi-turn memory?**
> Each API call sends a prompt/message array, runs inference from scratch, and returns a response; the model server keeps no session memory. LangGraph persists `messages` in graph state (typically via `MessagesState` and a checkpointer like `MemorySaver` or PostgresSaver) and replays the relevant history on the next node invocation.

**Q2: Why do output tokens usually affect latency more than input tokens?**
> Input tokens are processed in parallel during the *prefill* phase to populate the KV cache. Output tokens must be generated sequentially one at a time during the *decode* phase, so wall-clock latency grows linearly with the number of generated tokens.

**Q3: What happens when `finish_reason` is `"length"` inside a graph node?**
> Generation stopped because it hit `max_tokens` (or the context limit) rather than a natural end-of-sequence token. Downstream parsers can receive incomplete text or malformed JSON, so the graph should either retry with a higher `max_tokens`, request a shorter output, or route to a fallback handler.

**Q4: Does setting `temperature=0.0` guarantee identical outputs across runs?**
> No. While it strongly favors greedy decoding (most deterministic behavior available), floating-point non-determinism, sparse MoE routing, and dynamic server batching on cloud GPUs can still produce minor variations across calls.

**Q5: How do you read token counts reliably when your graph supports OpenAI, Gemini, and Ollama?**
> Read the standardized `ai_message.usage_metadata` dictionary (`input_tokens`, `output_tokens`, `total_tokens`) provided by LangChain `>=1.0.0`, instead of parsing vendor-specific fields inside `response_metadata`.

**Q6: Why shouldn't you use a character-count rule like `len(text) / 4` as a hard production guardrail?**
> Characters-per-token varies sharply by content: English prose averages ~4 chars/token, whereas JSON, URLs, code symbols, numbers, and non-Latin scripts can take 1–2 chars/token. Use a rough ratio only for fast warnings with generous headroom (e.g., 20–30% buffer), or use a real tokenizer when precision matters.

## 19. Official Documentation & References

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)

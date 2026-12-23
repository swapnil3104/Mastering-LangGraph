# Notes — Model Providers

> Module: **05 — LLM Integration** | Lesson: **07 — Model Providers**

## 1. Introduction

Different LLM providers excel at different workloads: OpenAI leads in ecosystem tooling and strict JSON-schema support, Google Gemini shines on huge multimodal context windows and competitive pricing, and Ollama runs open-weights models locally with zero data egress and zero per-token API cost. A well-structured LangGraph lets you run **one graph topology** across all three without scattering vendor imports through your business logic.

## 2. What Is the Concept

**Multi-Provider Architecture** separates your LangGraph domain logic (state, prompts, nodes, routing edges) from provider-specific initialization and quirks using LangChain's `BaseChatModel` abstraction and `init_chat_model()`.

## 3. Why It Is Important

- **Outage Resilience:** When one vendor has degraded latency or 429 rate limits, you can route or fail over to another provider.
- **Cost & Capability Optimization:** Use Gemini Flash for massive-context document ingestion, OpenAI mini/frontier for strict tool workflows, and Ollama for local dev or regulated PII data.
- **Contract Portability:** Keeping graph nodes typed against `BaseChatModel` avoids painful rewrites when new model generations release.

## 4. Core Concepts & Terminology

| Dimension | OpenAI (`langchain-openai`) | Google Gemini (`langchain-google-genai`) | Ollama (`langchain-ollama`) |
| :--- | :--- | :--- | :--- |
| **`init_chat_model` prefix** | `"openai:<model>"` | `"google_genai:<model>"` | `"ollama:<model>"` |
| **Native class** | `ChatOpenAI` | `ChatGoogleGenerativeAI` | `ChatOllama` |
| **Auth / Runtime** | `OPENAI_API_KEY` | `GOOGLE_API_KEY` | Local daemon (`localhost:11434`) |
| **Data Privacy** | Cloud API (enterprise ZDR opt) | Cloud API (enterprise VPC/Vertex opt) | **100% local / zero egress** |
| **Structured Output** | Strict `json_schema` + `function_calling` | Native `response_schema` + tool calling | `format="json"` / schema (model-dependent) |
| **Biggest Strength** | Mature tool calling & ecosystem | Massive context & native multimodal | Offline dev, free iteration, privacy |

## 5. How It Works Internally

1. `init_chat_model("provider:model", **kwargs)` splits the prefix and lazily imports the matching integration package (`langchain_openai`, `langchain_google_genai`, `langchain_ollama`).
2. Each provider adapter translates LangChain `BaseMessage` arrays into its native REST/gRPC payload (mapping roles, tool-call IDs, and schema definitions).
3. Responses are normalized back into `AIMessage` with `content`, `tool_calls`, standardized `usage_metadata`, and provider-specific `response_metadata`.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    GRAPH["Provider-Agnostic LangGraph<br/>(depends only on BaseChatModel)"] --> FACTORY["build_provider_model(provider, model)"]
    FACTORY -->|"openai:*"| OAI["ChatOpenAI<br/>(langchain-openai)"]
    FACTORY -->|"google_genai:*"| GEM["ChatGoogleGenerativeAI<br/>(langchain-google-genai)"]
    FACTORY -->|"ollama:*"| OLL["ChatOllama<br/>(langchain-ollama)"]
    OAI --> NORM["Normalized AIMessage<br/>(content, tool_calls, usage_metadata)"]
    GEM --> NORM
    OLL --> NORM
    NORM --> GRAPH
```

## 7. Important APIs, Classes, Methods, and Parameters

- `langchain.chat_models.init_chat_model("openai:gpt-4o-mini", temperature=0.0)`
- `langchain.chat_models.init_chat_model("google_genai:gemini-2.5-flash", temperature=0.0)`
- `langchain.chat_models.init_chat_model("ollama:llama3.2", temperature=0.0)`
- Direct provider classes (when you need specialized kwargs):
  - `from langchain_openai import ChatOpenAI`
  - `from langchain_google_genai import ChatGoogleGenerativeAI`
  - `from langchain_ollama import ChatOllama`

## 8. Syntax & Code Explanations

```python
from langchain.chat_models import init_chat_model

def create_provider_model(provider_model: str, temperature: float = 0.0):
    """Single factory isolating provider-specific kwargs from graph nodes."""
    provider, _, _ = provider_model.partition(":")
    kwargs: dict = {"temperature": temperature, "timeout": 30}
    if provider == "ollama":
        kwargs.pop("timeout", None)  # Local inference can take longer on CPU
        kwargs["base_url"] = "http://localhost:11434"
    return init_chat_model(provider_model, **kwargs)
```

## 9. Step-by-Step Implementation

1. Isolate all provider selection logic in a single `providers.py` factory module.
2. Keep graph nodes importing only `BaseChatModel` and `langchain_core.messages`.
3. Normalize capability flags (e.g., `supports_strict_schema`, `max_context_tokens`) in your provider config.
4. Build a contract test that executes the exact same compiled LangGraph against each target provider (mocked in CI, live in nightly integration tests).
5. Drill down into [01-openai/](./01-openai/README.md), [02-google-gemini/](./02-google-gemini/README.md), and [03-ollama/](./03-ollama/README.md) for tuning specifics.

## 10. Practical Examples

See [code/01_model_providers.py](./code/01_model_providers.py) for an offline-runnable example executing **one** unchanged LangGraph across simulated OpenAI, Google Gemini, and Ollama providers, verifying identical normalized output contracts (`provider_name`, `reply`, `usage_metadata`).

## 11. Expected Output (Illustrative)

> *Note: `langgraph` is not preinstalled in this audit environment; illustrative output of running `python code/01_model_providers.py` with `langgraph>=1.0.0` and `langchain-core>=1.0.0`.*

```text
=== Multi-Provider Adapter Offline Demo ===
- provider=openai       model=gpt-4o-mini       tokens=28 status=ok
- provider=google_genai model=gemini-2.5-flash  tokens=26 status=ok
- provider=ollama       model=llama3.2          tokens=24 status=ok
Same graph ran identically across all 3 providers!
All assertions passed!
```

## 12. Real-World Applications

- **Enterprise Deployments:** Cloud OpenAI/Gemini for general staff, local Ollama for air-gapped or strictly regulated departments.
- **Multi-Vendor Failover:** Primary OpenAI → secondary Gemini → emergency local Ollama.
- **Cost-Effective Prototyping:** Develop loops locally with Ollama (free), run automated CI with fakes, deploy production with OpenAI or Gemini.

## 13. Advantages & Limitations

### Advantages
- Eliminates vendor lock-in across graph nodes and tests.
- Simplifies side-by-side benchmarking across providers on the same eval dataset.
- Enables seamless regional/privacy deployment choices.

### Limitations
- Lowest-common-denominator abstractions hide niche features (e.g., Gemini safety settings, OpenAI reasoning params, Ollama `keep_alive`).
- Subtle prompt sensitivity means a prompt tuned on OpenAI may need slight edits for small local Ollama models.
- Message-ordering rules differ slightly (e.g., some providers disallow empty messages or consecutive identical roles).

## 14. Common Mistakes & Troubleshooting

- **Missing Integration Package:** Calling `init_chat_model("google_genai:...")` without `pip install langchain-google-genai` raises an `ImportError`.
- **Leaking Vendor-Specific `response_metadata`:** Reading `response_metadata["token_usage"]` works on OpenAI but breaks on Gemini/Ollama; always use `usage_metadata`.
- **Assuming Small Local Models Match Frontier Tool Calling:** A 3B–8B local model may need simpler schemas and explicit few-shot examples compared to GPT-4o or Gemini 2.5.

## 15. Best Practices

1. Keep provider imports strictly inside your factory module—never inside individual LangGraph nodes.
2. Always read normalized `usage_metadata` rather than provider-specific token keys.
3. Run your structured-output and tool-calling eval suite whenever switching providers.
4. Keep prompts clean and concise with explicit system instructions and single-turn tool discipline.
5. Check the dedicated deep-dive guides for [OpenAI](./01-openai/README.md), [Google Gemini](./02-google-gemini/README.md), and [Ollama](./03-ollama/README.md).

## 16. Comparison with Related Concepts

- **Unified Adapter (`init_chat_model`)** vs **Direct Provider Class (`ChatOpenAI`, etc.):** Start with `init_chat_model()` for portability; drop down to direct provider classes only when passing deeply specialized vendor kwargs.

## 17. Key Takeaways

- Keep LangGraph nodes coupled only to `BaseChatModel`, never to a vendor SDK.
- Normalize telemetry with `AIMessage.usage_metadata` across OpenAI, Gemini, and Ollama.
- Test behavioral portability with an eval suite because model capabilities and prompt sensitivity vary by provider.

## 18. Interview Questions & Answers

**Q1: Why is isolating provider initialization inside a factory module valuable in LangGraph?**
> Nodes depend only on the `BaseChatModel` interface, so you can swap cloud vendors, run offline mocks in CI, or add cross-provider fallbacks without modifying graph topology or business logic.

**Q2: What subtle incompatibilities commonly appear when switching a graph from OpenAI to Gemini or Ollama?**
> Different structured-output guarantees (`strict` JSON schema vs `format="json"`), varying sensitivity to complex tool schemas (especially on small local models), provider-specific `response_metadata` keys, and different timeout/rate-limit characteristics.

**Q3: When should you use a direct class like `ChatGoogleGenerativeAI` instead of `init_chat_model()`?**
> When you need IDE autocomplete and explicit typing for provider-specific options such as Gemini `safety_settings` / `thinking_budget`, Ollama `keep_alive` / `num_ctx`, or OpenAI `reasoning_effort` / `service_tier`.

**Q4: How do you decide between OpenAI, Google Gemini, and Ollama for a new LangGraph feature?**
> Evaluate strict tool/schema reliability, context-window needs (including multimodality), latency/cost budget, and data-residency/privacy rules. Use Ollama when zero egress or free local iteration is paramount; Gemini for ultra-long or multimodal inputs; OpenAI for mature strict schemas and broad enterprise tooling.

**Q5: How do you keep unit tests fast when supporting multiple providers?**
> Parameterize tests against deterministic `BaseChatModel` fakes matching each provider's contract, and reserve live API tests for a separate opt-in integration suite gated on API keys.

## 19. Official Documentation & References

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [OpenAI Deep Dive](./01-openai/README.md) • [Google Gemini Deep Dive](./02-google-gemini/README.md) • [Ollama Deep Dive](./03-ollama/README.md)

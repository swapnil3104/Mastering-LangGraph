# Notes — Ollama (Local Models)

> Module: **05 — LLM Integration** | Provider: **07.03 — Ollama**

## 1. Introduction

Ollama makes running quantized open-weights LLMs locally as simple as `ollama pull llama3.2`. Combined with LangChain's standalone `langchain-ollama` package (`ChatOllama` / `init_chat_model("ollama:...")`), you can build privacy-first, offline-capable LangGraph workflows with zero per-token API bills—and seamlessly promote the same graph topology to cloud providers later.

## 2. What Is the Concept

`ChatOllama` connects over local HTTP (`http://localhost:11434` by default) to the Ollama runtime while conforming fully to LangChain's `BaseChatModel` interface.

## 3. Why It Is Important

- **Zero Data Egress / Privacy:** Sensitive legal, healthcare, or proprietary source code never leaves your machine or private VPC.
- **Zero Per-Token Cost:** Iterate rapidly on multi-step LangGraph loops, evals, and RAG pipelines without burning cloud credits.
- **Air-Gapped & Offline Development:** Work reliably without internet access or vendor rate limits.

## 4. Core Concepts & Terminology

| Parameter | Meaning |
| :--- | :--- |
| `base_url` | Ollama server endpoint (default `http://localhost:11434`). |
| `num_ctx` | Effective context window size (watch out: Ollama's default can be much smaller than the model's max context!). |
| `keep_alive` | How long the model stays loaded in RAM/VRAM after a request (e.g., `"5m"`, `"0"`, `"-1"`). |
| `format` | `"json"` or a JSON schema for constrained local generation. |
| Quantization (`Q4_K_M`, `Q8_0`) | Trades slight precision for dramatically lower RAM/VRAM and faster token generation. |

## 5. How It Works Internally

1. `init_chat_model("ollama:llama3.2")` imports `langchain_ollama.ChatOllama`.
2. On first invocation, Ollama loads the GGUF model weights into GPU VRAM (or system RAM/CPU fallback), which causes a **cold-start delay**.
3. Subsequent requests reuse the resident model until `keep_alive` expires, returning responses with normalized `usage_metadata` (`input_tokens`, `output_tokens`, `total_tokens`).

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    NODE["LangGraph Node<br/>(zero-egress local policy)"] --> INIT["init_chat_model('ollama:...')<br/>(ChatOllama)"]
    INIT -->|"http://localhost:11434"| DAEMON["Ollama Daemon"]
    DAEMON --> MEM{"Model Warm<br/>in VRAM/RAM?"}
    MEM -- "No (cold start)" --> LOAD["Load Quantized Weights"]
    MEM -- "Yes" --> GEN["Local Inference<br/>(num_ctx, keep_alive)"]
    LOAD --> GEN
    GEN --> OUT["AIMessage (cost=$0 API)"]
```

## 7. Important APIs, Classes, Methods, and Parameters

- `init_chat_model("ollama:llama3.2", temperature=0.0, num_ctx=8192)`
- `from langchain_ollama import ChatOllama`
  - `model`: local pulled tag (e.g., `"llama3.2"`, `"qwen2.5:7b"`, `"mistral"`).
  - `base_url`: default `"http://localhost:11434"`.
  - `num_ctx`: explicitly set context size to avoid silent truncation!
  - `keep_alive`: control memory residency vs cold-start latency.
  - `temperature`: `0.0` for structured/tool nodes.

## 8. Syntax & Code Explanations

```python
# Live usage (requires local Ollama daemon + `pip install langchain-ollama`)
from langchain_ollama import ChatOllama

local_llm = ChatOllama(
    model="llama3.2",
    base_url="http://localhost:11434",
    temperature=0.0,
    num_ctx=8192,
    keep_alive="10m",
)
```

Notice we use `ChatOllama` directly here when tuning `num_ctx` and `keep_alive`, or `init_chat_model("ollama:llama3.2", temperature=0.0)` for portable defaults.

## 9. Step-by-Step Implementation

1. Install Ollama and pull a target model (`ollama pull llama3.2`).
2. Install `pip install langchain-ollama` (avoid deprecated `langchain_community.chat_models.ChatOllama`!).
3. Explicitly set `num_ctx` large enough for your system prompt + history + RAG chunks + output reserve.
4. Set `keep_alive` appropriately so multi-node LangGraph workflows don't reload weights between steps.
5. Handle `ConnectionError` gracefully in case the local Ollama daemon is stopped.

## 10. Practical Examples

See [code/01_ollama.py](./code/01_ollama.py) for an offline-runnable LangGraph example featuring:

- Local-only privacy-enforced configuration (`base_url`, `num_ctx`, `keep_alive`).
- Graceful handling of a simulated daemon-unreachable `ConnectionError`.
- Normalized `usage_metadata` tracking with `$0.00` external API cost.

## 11. Expected Output (Illustrative)

> *Note: `langgraph` is not preinstalled in this audit environment; illustrative output of running `python code/01_ollama.py`.*

```text
=== Ollama Integration Offline Demo ===
Config num_ctx       : 8192, keep_alive=10m
Case 1 (warm local)  : status=ok, tokens=42, api_cost=$0.00
Case 2 (daemon down) : status=ollama_unavailable (graceful error, no crash)
All assertions passed!
```

## 12. Real-World Applications

- **Regulated / Air-Gapped Enterprises:** Internal summarization, triage, and PII redaction without external network access.
- **Local Development & Prompt Iteration:** Free rapid graph prototyping on developer laptops before deploying to OpenAI/Gemini.
- **Hybrid Privacy Routing:** Route normal queries to cloud APIs and sensitive/tagged documents strictly to local Ollama.

## 13. Advantages & Limitations

### Advantages
- Complete data privacy and zero per-token API spend.
- No external rate limits or vendor outages.
- Drop-in `BaseChatModel` compatibility inside LangGraph nodes.

### Limitations
- Cold-start loading latency when weights aren't warm in VRAM/RAM.
- Smaller quantized models (3B–8B) struggle more than frontier cloud models with complex multi-tool schemas and strict nested JSON.
- Throughput depends heavily on local GPU VRAM / Apple Silicon unified memory; CPU-only inference is slow for long prompts.

## 14. Common Mistakes & Troubleshooting

- **Importing Deprecated `langchain_community.chat_models.ChatOllama`:** Always use `from langchain_ollama import ChatOllama`.
- **Leaving Default `num_ctx` Too Small:** Ollama silently truncates older messages from the prompt when history exceeds the configured `num_ctx`!
- **Cold-Start Unloading Between Nodes:** Using `keep_alive=0` forces reloading multi-GB weights on every single graph node call.
- **Forgetting to Pull the Model First:** Invoking `"ollama:qwen2.5:7b"` before running `ollama pull qwen2.5:7b` fails with a model-not-found error.

## 15. Best Practices

1. Always configure `num_ctx` explicitly and size it to fit your hardware RAM/VRAM.
2. Keep `keep_alive` warm (e.g., `"10m"`) during active multi-node graph sessions.
3. Keep prompts and Pydantic schemas **shorter and simpler** when targeting 3B–8B local models.
4. Add a clear health check / connection-error handler informing operators to start `ollama serve`.

## 16. Comparison with Related Concepts

- Compared to **OpenAI / Google Gemini**: Ollama wins on privacy, offline availability, and zero API billing; cloud providers win on frontier reasoning, strict schema fidelity, massive context, and elastic concurrency.

## 17. Key Takeaways

- Use `langchain-ollama` (`ChatOllama` / `init_chat_model("ollama:...")`), never `langchain_community`.
- Explicitly set `num_ctx` and `keep_alive` for predictable local LangGraph execution.
- Pair smaller local models with crisp prompts and simple schemas.

## 18. Interview Questions & Answers

**Q1: Why must you explicitly set `num_ctx` when using `ChatOllama` in LangGraph?**
> Ollama's default runtime context window can be much smaller than the model's advertised maximum (historically as low as 2048–4096 tokens). If your LangGraph prompt exceeds `num_ctx`, older messages or system instructions can be silently truncated.

**Q2: What does `keep_alive` control in `ChatOllama`, and why does it matter in multi-node graphs?**
> It controls how long model weights remain resident in VRAM/RAM after an API call. If set too low, weights unload and reload between graph nodes, adding seconds of cold-start latency to every step.

**Q3: Which package should you install for Ollama in LangChain `>=1.0.0`?**
> `langchain-ollama` (providing `from langchain_ollama import ChatOllama`), not the legacy `langchain_community.chat_models.ChatOllama`.

**Q4: How do you adjust prompt/schema design for a local 7B model compared to a cloud frontier model?**
> Keep schemas flat and small, restrict `Literal` enum options, add 1–2 concrete few-shot examples, set `temperature=0.0`, and reduce unnecessary system-prompt verbosity.

**Q5: How do you combine Ollama with cloud providers in a privacy-aware LangGraph?**
> Run a deterministic classifier/PII-check node first. Route `contains_pii=True` records strictly to a local `ChatOllama` node with zero external fallback (never fail over sensitive data to the cloud!), while non-sensitive traffic uses cloud models.

## 19. Official Documentation & References

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Ollama Official Site](https://ollama.com/)

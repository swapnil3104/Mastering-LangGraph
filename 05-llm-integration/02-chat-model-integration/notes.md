# Notes — Chat Model Integration

> Module: **05 — LLM Integration** | Lesson: **02 — Chat Model Integration**

## 1. Introduction

Hardcoding `ChatOpenAI(...)` directly inside every LangGraph node makes testing painful, vendor switching brittle, and streaming inconsistent. LangChain `>=1.0.0` solves this with the unified `init_chat_model()` factory and the `BaseChatModel` Runnable contract, while LangGraph `>=1.0.0` automatically intercepts token chunks when you pass `stream_mode="messages"`.

## 2. What Is the Concept

**Chat Model Integration** is the architectural pattern for instantiating, injecting, invoking, and streaming chat models inside LangGraph nodes:

- **Unified Initialization:** Creating models from provider strings like `"openai:gpt-4o-mini"`, `"google_genai:gemini-2.5-flash"`, or `"ollama:llama3.2"` via `init_chat_model()`.
- **Clean Node Injection:** Supplying the model via a graph-builder function or `RunnableConfig` rather than instantiating it per request or storing it in state.
- **Standard Execution Modes:** Calling `invoke`, `ainvoke`, `batch`, `stream`, or `astream` through one interface.
- **Graph-Level Token Streaming:** Receiving `(AIMessageChunk, metadata)` tuples from `graph.stream(..., stream_mode="messages")` even when nodes call `model.invoke()` internally.

## 3. Why It Is Important

- **Vendor Portability:** Swap providers in configuration instead of rewriting node logic.
- **Deterministic Testing:** Pass a fake/mock `BaseChatModel` into `build_graph(model)` to test routing and state updates in milliseconds without API keys or spend.
- **Better UX via Streaming:** Emit tokens as soon as the model generates them rather than making users stare at a spinner for 5–10 seconds.
- **Checkpoint Safety:** Keeping model client objects outside state preserves full checkpoint serialization (SQLite/Postgres/JSON).

## 4. Core Concepts & Terminology

| Concept | Description |
| :--- | :--- |
| **`init_chat_model()`** | Single factory returning a provider-specific `BaseChatModel` based on `"provider:model"` prefix or `model_provider` kwarg. |
| **`BaseChatModel`** | Abstract Runnable implemented by `ChatOpenAI`, `ChatGoogleGenerativeAI`, `ChatOllama`, and test fakes. |
| **`AIMessageChunk`** | Incremental token piece yielded during streaming; supports `+` concatenation into a full `AIMessage`. |
| **`stream_mode="messages"`** | LangGraph stream mode that captures token chunks emitted by any chat model invoked inside a node. |
| **`metadata["langgraph_node"]`** | Dictionary field identifying which node emitted a given streamed token chunk. |
| **`RunnableConfig`** | Standard config dict (`{"configurable": {...}, "tags": [...]}`) passed as the second optional argument to nodes. |

## 5. How It Works Internally

1. **Initialization:** `init_chat_model("openai:gpt-4o-mini", temperature=0)` parses the provider prefix, dynamically imports the integration package (e.g., `langchain_openai`), and instantiates `ChatOpenAI`.
2. **Callback Propagation:** Inside a LangGraph execution, LangGraph attaches a callback handler via Python's `contextvars`. When a node calls `model.invoke(messages)`, the model checks if streaming callbacks are attached.
3. **Chunk Emission:** Under `graph.stream(input, stream_mode="messages")`, LangGraph intercepts each `AIMessageChunk` from the provider's streaming endpoint (or fake `_stream()` method) and yields `(chunk, metadata)` immediately to the caller.
4. **State Aggregation:** Once the node finishes, it returns `{"messages": [response]}` so `add_messages` appends the finalized `AIMessage` to state cleanly.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    CALLER["Caller<br/>graph.stream(state, stream_mode='messages')"] --> GRAPH["Compiled StateGraph"]
    GRAPH --> NODE["assistant_node(state, config)<br/>(Injected BaseChatModel)"]
    NODE --> INV["model.invoke(state['messages'])"]
    INV --> CB["LangGraph Callback Interceptor"]
    CB -->|"Yields (AIMessageChunk, metadata)"| CALLER
    INV -->|"Final AIMessage"| UPD["Return {'messages': [ai_msg]}"]
    UPD --> GRAPH
```

## 7. Important APIs, Classes, Methods, and Parameters

- `langchain.chat_models.init_chat_model(model: str, *, model_provider: str | None = None, temperature: float | None = None, max_tokens: int | None = None, timeout: float | None = None, max_retries: int | None = None, configurable_fields: ... = None)`
- `BaseChatModel.invoke(input, config=None)` → `AIMessage`
- `BaseChatModel.ainvoke(input, config=None)` → `Awaitable[AIMessage]`
- `BaseChatModel.batch(inputs, config=None)` → `list[AIMessage]`
- `BaseChatModel.stream(input, config=None)` → `Iterator[AIMessageChunk]`
- `BaseChatModel.astream(input, config=None)` → `AsyncIterator[AIMessageChunk]`
- `CompiledStateGraph.stream(input, config=None, stream_mode="messages")` → yields `(message_chunk, metadata)` tuples (also supports combining modes: `stream_mode=["updates", "messages"]`).
- `langgraph.graph.MessagesState` — Prebuilt `TypedDict` state with `messages: Annotated[list[AnyMessage], add_messages]`.

## 8. Syntax & Code Explanations

```python
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, MessagesState, StateGraph

def build_graph(model: BaseChatModel):
    def chat_node(state: MessagesState, config: RunnableConfig) -> dict:
        # Graph state holds only serializable messages, never the model client.
        reply = model.invoke(state["messages"], config=config)
        return {"messages": [reply]}

    graph = StateGraph(MessagesState)
    graph.add_node("chat", chat_node)
    graph.add_edge(START, "chat")
    graph.add_edge("chat", END)
    return graph.compile()

# Production:
# model = init_chat_model("openai:gpt-4o-mini", temperature=0.0, timeout=30)
# app = build_graph(model)
# for chunk, meta in app.stream({"messages": [("user", "Hi!")]}, stream_mode="messages"):
#     if meta.get("langgraph_node") == "chat":
#         print(chunk.content, end="", flush=True)
```

Passing `config=config` into `model.invoke(..., config=config)` ensures LangGraph's callbacks, tags, tracing, and `stream_mode="messages"` propagate reliably across Python versions (especially important in async code on older Python runtimes).

## 9. Step-by-Step Implementation

1. Write a `create_model()` factory function that chooses between a live `init_chat_model(...)` and an offline mock `BaseChatModel`.
2. Build your graph inside `build_graph(model: BaseChatModel)` so every node receives the model via closure (dependency injection).
3. Accept `config: RunnableConfig` in nodes and forward `config=config` when invoking the model.
4. Expose both standard execution (`app.invoke(...)`) and streaming (`app.stream(..., stream_mode="messages")`).
5. Filter streamed chunks by `metadata["langgraph_node"]` so internal router/classifier outputs don't leak into the user-visible stream.

## 10. Practical Examples

See [code/01_chat_model_integration.py](./code/01_chat_model_integration.py) for an offline-runnable example featuring:

- A custom streaming `BaseChatModel` implementing both `_generate()` and `_stream()`.
- Dependency-injected two-node LangGraph (`classifier` → `responder`).
- Filtering `stream_mode="messages"` output by `metadata["langgraph_node"] == "responder"` so internal classification tokens never leak to the end user.
- Demonstrating `model.batch()` for parallel independent prompts.

## 11. Expected Output (Illustrative)

> *Note: `langgraph` is not preinstalled in this audit environment; the output below illustrates running `python code/01_chat_model_integration.py` with `langgraph>=1.0.0` and `langchain-core>=1.0.0`.*

```text
=== Chat Model Integration Offline Demo ===
Invoke result classification : explanation
Invoke result reply          : init_chat_model() lets every LangGraph node stay provider-agnostic.
Batch results count          : 2
Streamed responder tokens    : 'init_chat_model() ' 'lets ' 'every ' 'LangGraph ' 'node ' 'stay ' 'provider-agnostic.'
Internal node chunks filtered: True
All assertions passed!
```

## 12. Real-World Applications

- **Real-Time Support Copilots:** Stream only the final customer-facing response node while silently running classification and guardrails nodes.
- **Multi-Environment CI/CD:** Run the exact same compiled graph topology with fake models in unit tests, Ollama in local dev, and OpenAI/Gemini in production.
- **High-Throughput Document Triage:** Use `batch()` or `abatch()` inside a fan-out node to process independent snippets concurrently.

## 13. Advantages & Limitations

### Advantages
- Zero vendor lock-in inside graph node code.
- Trivial unit testing without mocking HTTP sockets.
- Seamless token streaming across complex multi-node graphs.

### Limitations
- Some provider-specific kwargs (e.g., Gemini `safety_settings`, OpenAI `reasoning_effort`) still require conditional config.
- `stream_mode="messages"` emits chunks from *every* LLM node unless you filter by `langgraph_node` or tag (`tags=["nostream"]`).
- Instantiating `init_chat_model()` requires the matching provider package (e.g., `langchain-openai`) to be installed.

## 14. Common Mistakes & Troubleshooting

- **Storing `model` in `State`:** Causes `TypeError: Object is not JSON serializable` when attaching a checkpointer.
- **Forgetting `config=config` in Async Nodes:** Can break token streaming or LangSmith trace nesting.
- **Leaking Internal Node Tokens:** Displaying all `stream_mode="messages"` chunks without filtering dumps router classifications or JSON drafts to users.
- **Re-instantiating the Client Inside Every Node Call:** Wastes TCP connection pools and adds initialization overhead per step.

## 15. Best Practices

1. Create model clients once per app/configuration (or cache via `@lru_cache`) and inject them via `build_graph(model)`.
2. Tag internal helper models or filter `stream_mode="messages"` using `metadata["langgraph_node"]`.
3. Forward `config=config` to every `model.invoke()` / `model.ainvoke()` call inside a node.
4. Prefer `ainvoke()` / `astream()` in async web servers (FastAPI) so the event loop never blocks.
5. Keep a `GenericFakeChatModel` or minimal `BaseChatModel` subclass in tests for CI reliability.

## 16. Comparison with Related Concepts

| Pattern | Pros | Cons | Best Used For |
| :--- | :--- | :--- | :--- |
| Global module-level model | Minimal boilerplate | Hard to test or swap per request | Quick prototypes |
| Closure / builder DI (`build_graph(model)`) | Clean tests, connection reuse, checkpoint-safe | Fixed model per graph instance | Most production apps |
| `configurable_fields` via `RunnableConfig` | Per-request model switching | Slightly more setup | Multi-tenant SaaS & A/B testing |
| Model inside `State` | Never recommended | Breaks serialization & checkpointing | Avoid |

## 17. Key Takeaways

- Use `init_chat_model()` for unified, provider-agnostic initialization across LangChain `>=1.0.0`.
- Inject chat models via graph builders or `RunnableConfig` — never store them in `State`.
- Use `stream_mode="messages"` and filter by `metadata["langgraph_node"]` for clean streaming UX.
- Always pass `config=config` through to model calls inside nodes.

## 18. Interview Questions & Answers

**Q1: Why shouldn't you store a `ChatOpenAI` or `BaseChatModel` object inside LangGraph state?**
> Graph state must be serializable for checkpointing, time-travel debugging, and persistence across processes. A chat model client wraps HTTP connection pools, API keys, and callbacks that cannot be serialized cleanly and do not represent domain state.

**Q2: How do you stream tokens from only the final answer node while keeping a router node silent?**
> Run `graph.stream(input, stream_mode="messages")` and inspect the yielded `(chunk, metadata)` pair, printing/forwarding only when `metadata.get("langgraph_node") == "responder"` (or attach a tag like `tags=["user_facing"]` to the responder node).

**Q3: What is the difference between `stream_mode="updates"` and `stream_mode="messages"`?**
> `stream_mode="updates"` emits the partial state dict returned by each node *after* the node completes. `stream_mode="messages"` emits incremental `AIMessageChunk` tokens *while* an LLM node is generating. You can pass `stream_mode=["updates", "messages"]` to receive both.

**Q4: How do you structure LangGraph code so unit tests never spend money or need API keys?**
> Accept `model: BaseChatModel` as a parameter to `build_graph(model)`. Pass a real `init_chat_model(...)` in production and a deterministic fake `BaseChatModel` subclass in tests.

**Q5: Why should `model.invoke()` receive `config=config` inside a node?**
> Passing `RunnableConfig` forwards callbacks, run IDs, tags, and LangGraph's message streaming context into the model call so token streaming, tracing, and cancellation work reliably.

## 19. Official Documentation & References

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

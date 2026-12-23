# Notes — First LangGraph Program

> Comprehensive 19-section study guide dissecting your first runnable offline LangGraph program ([`code/01_hello_langgraph.py`](./code/01_hello_langgraph.py)). For a multi-turn LLM chatbot extension, pair these notes with [../02-environment-setup/first-langgraph-program.md](../02-environment-setup/first-langgraph-program.md).

---

## 1. Introduction

Every LangGraph application—from a two-node greeting script to a distributed multi-agent orchestrator—follows the exact same core rhythm. By mastering a tiny, deterministic, zero-API-key program first, you separate **graph mechanics** (state schemas, partial updates, compilation, invocation, streaming) from LLM prompt randomness and billing costs.

---

## 2. What Is the Concept?

Your first LangGraph program models a **two-step text transformation pipeline** as a `StateGraph`:

1. **Define State:** Declare a `TypedDict` schema (`GreetingState`) with `name` and `greeting`.
2. **Write Nodes:** Implement two plain Python functions (`create_greeting`, `emphasize`) returning partial update dicts.
3. **Wire the Graph:** Instantiate `StateGraph(GreetingState)`, register both nodes, and connect `START → create_greeting → emphasize → END`.
4. **Compile & Invoke:** Call `builder.compile()` and run `app.invoke({"name": "Developer", "greeting": ""})`.

---

## 3. Why It Is Important

- **Establishes muscle memory:** The exact same 4-step rhythm scales up to RAG, tool calling, retries, subgraphs, and HITL workflows.
- **Fast local iteration:** Zero network latency and zero API keys let you debug schemas, reducers, and routing in milliseconds.
- **Prevents early anti-patterns:** Learning to return partial dicts (instead of mutating `state` in place) eliminates a whole class of subtle concurrency and persistence bugs later.
- **Enables instant inspection:** Compiled graphs expose `get_graph().draw_mermaid()` and `stream()` out of the box.

---

## 4. Core Concepts & Terminology

| Concept | Definition in This Program |
| :--- | :--- |
| **`GreetingState(TypedDict)`** | Shared schema declaring `name: str` and `greeting: str` |
| **Partial State Update** | Returning `{"greeting": "..."}` instead of returning/mutating the entire input dict |
| **Node Callable** | Plain function accepting `state` and returning `dict[str, Any]` |
| **`START` / `END` Sentinels** | Built-in virtual nodes marking graph entry and termination |
| **`StateGraph`** | Declarative builder used before compilation |
| **`CompiledStateGraph`** | Immutable executable returned by `builder.compile()` |
| **`invoke()` vs `stream()`** | `invoke()` waits for the final state; `stream()` yields updates super-step by super-step |
| **`draw_mermaid()`** | Renders compiled topology as Mermaid flowchart syntax |

---

## 5. How It Works Internally

When `builder.compile()` runs on `GreetingState`:

1. LangGraph inspects the type annotations on `GreetingState` and creates **two `LastValue` state channels**: `name` and `greeting`.
2. It validates that every node referenced by `add_edge()` exists and that a path exists from `START` to `END`.
3. During `app.invoke({"name": "Developer", "greeting": ""})`:
   - **Initialization:** Initial input values populate channels (`name="Developer"`, `greeting=""`).
   - **Super-step 1:** `create_greeting` reads the snapshot and returns `{"greeting": "Hello, Developer! Welcome to Mastering LangGraph."}`. The `greeting` channel updates while `name` remains unchanged.
   - **Super-step 2:** `emphasize` reads the new snapshot and returns `{"greeting": "Hello, Developer! Welcome to Mastering LangGraph. Let's build stateful AI workflows."}`. The `greeting` channel updates again.
   - **Termination:** The outgoing edge points to `END`, so no further nodes are scheduled and the final snapshot dictionary is returned.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    IN["Input:\n{name: 'Developer', greeting: ''}"] --> S(["START"])
    S -->|"Super-step 1"| N1["create_greeting\nreturns {'greeting': 'Hello, Developer! ...'}"]
    N1 -->|"Super-step 2"| N2["emphasize\nreturns {'greeting': '... Let's build stateful AI workflows.'}"]
    N2 --> E(["END"])
    E --> OUT["Final State:\n{name: 'Developer', greeting: 'Hello, Developer! ...'}"]
```

---

## 7. Important APIs, Classes, Methods & Parameters

| Symbol | Import / Call | Parameters & Behavior |
| :--- | :--- | :--- |
| `StateGraph(state_schema)` | `from langgraph.graph import StateGraph` | Accepts `state_schema`, optional `input_schema`, `output_schema`, `context_schema` |
| `START`, `END` | `from langgraph.graph import START, END` | Entry and exit sentinel constants |
| `builder.add_node(node, action)` | Method on `StateGraph` | Registers callable `action` under string key `node` |
| `builder.add_edge(start_key, end_key)` | Method on `StateGraph` | Adds unconditional directed transition |
| `builder.compile(checkpointer=None)` | Method on `StateGraph` | Validates topology and produces runnable compiled graph |
| `app.invoke(input, config=None)` | Method on compiled graph | Synchronous execution returning final state dict |
| `app.stream(input, stream_mode="updates")` | Method on compiled graph | Yields per-node update dicts (or `"values"` for full snapshots) |
| `app.get_graph().draw_mermaid()` | Inspection helper | Returns Mermaid flowchart source string |
| `app.get_graph().draw_ascii()` | Inspection helper | Prints ASCII graph (requires optional `grandalf`) |

---

## 8. Syntax & Code Explanations

Walking through [`code/01_hello_langgraph.py`](./code/01_hello_langgraph.py) section by section:

```python
class GreetingState(TypedDict):
    name: str
    greeting: str
```

- Defines the contract shared by every node. Any key returned by a node that is **not** declared here is ignored by default.

```python
def create_greeting(state: GreetingState) -> dict[str, Any]:
    name = state.get("name", "Developer").strip() or "Developer"
    return {"greeting": f"Hello, {name}! Welcome to Mastering LangGraph."}
```

- Safely handles empty or whitespace-only `name` values with `.strip() or "Developer"`.
- Returns **only** `{"greeting": ...}`—never mutating `state["greeting"]` in place.

```python
def emphasize(state: GreetingState) -> dict[str, Any]:
    current_greeting = state.get("greeting", "")
    return {"greeting": f"{current_greeting} Let's build stateful AI workflows."}
```

- Reads the `greeting` written by the previous super-step and writes an updated value back to the same `greeting` channel.

```python
def build_app() -> Any:
    builder = StateGraph(GreetingState)
    builder.add_node("create_greeting", create_greeting)
    builder.add_node("emphasize", emphasize)
    builder.add_edge(START, "create_greeting")
    builder.add_edge("create_greeting", "emphasize")
    builder.add_edge("emphasize", END)
    return builder.compile()
```

- Keeping graph construction in a reusable factory function (`build_app()`) makes it easy to import into unit tests, notebooks, or `langgraph.json`.

---

## 9. Step-by-Step Implementation

1. Create a file named `01_hello_langgraph.py` inside your project.
2. Add `from __future__ import annotations`, `from typing import Any, TypedDict`, and `from langgraph.graph import END, START, StateGraph`.
3. Declare `GreetingState(TypedDict)` with `name: str` and `greeting: str`.
4. Implement `create_greeting` and `emphasize` returning partial update dicts.
5. Write `build_app()` to register both nodes, connect edges from `START` to `END`, and return `builder.compile()`.
6. Add `main()` invoking `app.invoke({"name": "Developer", "greeting": ""})` wrapped with `try/except`, and guard execution with `if __name__ == "__main__": raise SystemExit(main())`.

---

## 10. Practical Examples

### Example A: Run the Starter Script

```bash
python 00-foundations/04-first-langgraph-program/code/01_hello_langgraph.py
```

### Example B: Stream Super-Step Updates & Print Mermaid Diagram

```python
from importlib import import_module

# Assuming 01_hello_langgraph.py is on PYTHONPATH or run inline:
app = build_app()

# 1. Inspect Mermaid topology
print(app.get_graph().draw_mermaid())

# 2. Stream per-node deltas
for update in app.stream({"name": "Asha", "greeting": ""}, stream_mode="updates"):
    print("Update:", update)
```

---

## 11. Expected Output

> **Note (Illustrative Output):** `langgraph` is not preinstalled in the static audit environment where these notes were verified. Run the script inside your Python `>= 3.11` virtual environment with `langgraph>=1.0.0` installed to reproduce live output.

**Illustrative output of `code/01_hello_langgraph.py`:**

```text
Hello, Developer! Welcome to Mastering LangGraph. Let's build stateful AI workflows.
```

**Illustrative output of Example B (`stream_mode="updates"`):**

```text
Update: {'create_greeting': {'greeting': 'Hello, Asha! Welcome to Mastering LangGraph.'}}
Update: {'emphasize': {'greeting': "Hello, Asha! Welcome to Mastering LangGraph. Let's build stateful AI workflows."}}
```

---

## 12. Real-World Applications

Even a simple deterministic multi-node pattern directly mirrors real production building blocks:

- **Input normalization pipelines:** Sanitize user text → validate length/policy → enrich metadata before calling an LLM.
- **Formatting & post-processing graphs:** Generate draft → strip disallowed patterns → append citations/disclaimers.
- **Template & localization routers:** Detect locale → select greeting/response template → emit final formatted payload.
- **Unit-testable node scaffolding:** Verifying graph wiring cleanly before plugging in paid LLM API calls.

---

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Zero API keys, zero latency, 100% deterministic | Linear flow does not yet demonstrate cycles or parallel fan-out |
| Easy to unit-test every node as a plain Python function | `TypedDict` validates types statically, not at runtime (use Pydantic for runtime validation) |
| Clean factory pattern (`build_app()`) ready for reuse | No checkpointer attached yet, so state is discarded after `invoke()` returns |
| Visualizes cleanly via `draw_mermaid()` without extra packages | Slightly more lines than chaining two string functions manually |

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Returning `state` after `state["greeting"] = ...` | Mutates input dict in place; fragile with parallel nodes | Return a fresh partial dict `{"greeting": ...}` |
| Returning a misspelled key like `{"greetings": ...}` | Value silently dropped; `greeting` stays `""` | Match exact keys declared in `GreetingState` |
| Missing `add_edge(START, "create_greeting")` | `ValueError: Graph must have an entrypoint` on compile | Always connect `START` to at least one node |
| Missing `add_edge("emphasize", END)` | Graph compiles without explicit exit or terminates unexpectedly | Connect terminal node(s) to `END` |
| Calling `builder.invoke(...)` instead of `app.invoke(...)` | `AttributeError` — `StateGraph` is not runnable | Call `app = builder.compile()` first |
| Forgetting `build_app()` returns `builder.compile()` | Returning `builder` instead of compiled graph | Always return `builder.compile()` |

---

## 15. Best Practices

1. **Wrap graph construction in `build_app()`:** Makes graphs importable by tests, notebooks, and `langgraph.json`.
2. **Use `state.get(key, default)` defensively** inside node functions when keys may be optional.
3. **Name nodes after actions** (`create_greeting`, `emphasize`) rather than vague labels (`node1`, `step2`) so traces and Mermaid diagrams read clearly.
4. **Test nodes directly AND end-to-end:** Call `create_greeting({"name": "Ada", "greeting": ""})` in fast unit tests, and run `app.invoke(...)` for integration checks.
5. **Print `draw_mermaid()` after adding branches** to verify topology matches intent.

---

## 16. Comparison with Related Concepts

| Aspect | Plain Function Pipeline (`emphasize(create_greeting(x))`) | `StateGraph` (`01_hello_langgraph.py`) |
| :--- | :--- | :--- |
| Shared state contract | Implicit arguments/return values | Explicit `TypedDict` schema (`GreetingState`) |
| Inspectable topology | None | Built-in `draw_mermaid()` / `draw_ascii()` |
| Streaming intermediate steps | Manual `print()` statements | Built-in `stream(stream_mode="updates" | "values")` |
| Extensibility to loops / HITL / memory | Requires rewrite | Add conditional edge, `interrupt()`, or `checkpointer` |
| Boilerplate for trivial 2-step code | Very low | Slightly higher |

---

## 17. Key Takeaways

- Every LangGraph program follows the **4-step rhythm**: Define State → Write Nodes → Wire Edges (`START`/`END`) → Compile & Invoke.
- Nodes receive the current snapshot and **must return partial update dicts** containing only modified keys.
- `builder.compile()` transforms the declarative `StateGraph` into an executable runnable supporting `invoke()`, `stream()`, and `get_graph()`.
- Keeping `build_app()` separate from `if __name__ == "__main__":` sets you up for clean unit testing and deployment.

---

## 18. Interview Questions & Answers

**Q1: What happens if you call `builder.compile()` without connecting `START` to any node?**  
A: LangGraph raises a validation error during compilation because the graph has no entrypoint to schedule in super-step 1.

**Q2: What happens if a node returns a dictionary key that is not declared in `GreetingState`?**  
A: By default, `StateGraph` only maintains channels declared in the state schema, so undeclared keys are ignored and will not appear in subsequent nodes' `state` or final output.

**Q3: What is the difference between `stream_mode="updates"` and `stream_mode="values"`?**  
A: `"updates"` yields only the partial dictionary returned by each node as it finishes (keyed by node name), making it ideal for auditing diffs. `"values"` yields the full merged state snapshot after each super-step.

**Q4: How does `GreetingState` differ if you switch from `TypedDict` to Pydantic `BaseModel`?**  
A: `TypedDict` gives lightweight runtime dicts with static-only type checking, whereas Pydantic `BaseModel` enforces runtime validation, default values, and coercion when inputs enter nodes or the graph.

**Q5: Why wrap graph creation in a `build_app()` function?**  
A: It cleanly decouples graph definition from CLI execution, prevents side effects on import, and lets tests, scripts, or `langgraph.json` reuse the compiled runnable directly.

---

## 19. Official Documentation & References

- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [LangGraph Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Using the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangChain Academy](https://academy.langchain.com/)
- [Extended First-Program Walkthrough in This Repo](../02-environment-setup/first-langgraph-program.md)

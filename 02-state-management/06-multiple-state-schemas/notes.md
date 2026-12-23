# Notes — Multiple State Schemas

## 1. Introduction

A single monolithic state schema works well for small graphs, but as workflows grow, internal bookkeeping multiplies—raw search hits, chain-of-thought scratchpads, grading rubrics, retry counters, and confidence scores. Exposing all of those fields as required inputs or noisy outputs makes your graph harder to call, test, and evolve.

LangGraph lets you define **multiple state schemas** on the same graph:
- **`input_schema`**: The clean subset of fields callers pass to `.invoke()`.
- **`output_schema`**: The clean subset of fields returned from `.invoke()`.
- **`OverallState`** (and optional **private schemas**): All internal working channels used by nodes during execution.

---

## 2. What Are Multiple State Schemas?

Instead of forcing one schema to serve as input contract, internal workspace, and output contract simultaneously, `StateGraph` accepts explicit boundary schemas:

```python
builder = StateGraph(
    OverallState,
    input_schema=InputState,
    output_schema=OutputState,
)
```

In addition, individual node functions can type-annotate their parameter using a **private schema** (e.g., `PrivateReasoningState`) to document and scope the exact fields they exchange with downstream nodes—even if those fields don't appear in `InputState` or `OutputState` (or even `OverallState`!).

---

## 3. Why It Is Important

- **Clean Public APIs:** Callers only send `{"question": "..."}` and receive `{"answer": "..."}`—no dummy placeholder keys like `internal_notes=""` or `confidence=0.0`.
- **Encapsulation & Refactoring Freedom:** You can rename, add, or remove internal scratchpad fields without breaking downstream clients.
- **Security & Privacy:** Internal prompts, raw retrieved PII documents, or scoring metadata never accidentally leak into public API responses.
- **Composable Subgraphs:** Subgraphs can expose minimal `input_schema`/`output_schema` interfaces when mounted inside larger parent graphs.
- **Mixed Schema Styles:** You can pair a strict Pydantic `input_schema` with a fast `TypedDict` `OverallState` (as explored in Lesson 02).

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`OverallState`** | The primary schema passed to `StateGraph(...)`; holds the union of channels shared across the graph. |
| **`input_schema`** | Defines the allowed keys accepted from callers at `START` (supersedes deprecated `input`). |
| **`output_schema`** | Defines the keys filtered and returned to callers at `END` (supersedes deprecated `output`). |
| **Private Schema** | A schema used only as a node's input annotation or return type to pass internal intermediate fields between specific nodes. |
| **Boundary Filtering** | LangGraph's automatic exclusion of keys not present in `input_schema` (on entry) or `output_schema` (on exit). |
| **Schema Coercion** | Converting state snapshots at entry/exit or node boundaries into the declared schema type. |

---

## 5. How It Works Internally

When LangGraph compiles `StateGraph(OverallState, input_schema=InputState, output_schema=OutputState)`:

1. **Channel registration:** LangGraph collects channels from `OverallState`, `input_schema`, `output_schema`, **and** any distinct private schemas annotated on nodes registered via `add_node`.
2. **Entry filtering:** When `.invoke(payload)` runs, LangGraph validates/filters `payload` against `input_schema` (keys only in `OverallState` cannot be injected from outside if omitted from `input_schema`, and if `input_schema` is Pydantic, validation runs immediately).
3. **Internal execution:** Nodes read from the full channel set (coerced to each node's annotated input type) and emit partial updates into any declared channel—including private ones.
4. **Exit filtering:** When execution reaches `END`, LangGraph projects the final channel snapshot onto **only the keys declared in `output_schema`**, discarding `internal_notes` and `confidence` from the returned dict. *(Note: full internal state is still preserved in checkpointers if a checkpointer is attached!)*

---

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    CALL["Caller: {question}"] --> IN["input_schema Filter (InputState)"]
    IN --> S0["OverallState: {question}"]
    S0 --> N1["Node: think(state: InputState)"]
    N1 -->|"writes internal_notes, confidence"| S1["OverallState: {question, internal_notes, confidence}"]
    S1 --> N2["Node: respond(state: OverallState)"]
    N2 -->|"writes answer"| S2["OverallState: {question, internal_notes, confidence, answer}"]
    S2 --> OUT["output_schema Filter (OutputState)"]
    OUT --> RES["Returned: {answer}"]
```

Notice that `internal_notes` and `confidence` live comfortably inside `OverallState` (and checkpoints/traces) while remaining invisible in the public return dict.

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Parameter | Location | Purpose |
| :--- | :--- | :--- |
| `StateGraph(state_schema, *, context_schema=None, input_schema=None, output_schema=None)` | `langgraph.graph` | Declares overall state plus optional public boundary and runtime context schemas. |
| `input_schema` | `StateGraph` kwarg | Restricts/validates graph input keys (`>=1.0.0`). |
| `output_schema` | `StateGraph` kwarg | Restricts graph output keys (`>=1.0.0`). |
| `context_schema` | `StateGraph` kwarg | Defines read-only runtime dependency schema (`>=1.0.0`). |
| `builder.add_node(name, fn, *, input_schema=...)` | `StateGraph` | Optional explicit per-node input schema override (otherwise inferred from `fn`'s type annotation). |

> **Current (`>=1.0.0`) vs Deprecated APIs:**
> - Use **`input_schema`** and **`output_schema`** (deprecated: `input`, `output`).
> - Use **`context_schema`** (deprecated: `config_schema`).
> - Use **`StateGraph(MessagesState)`** (deprecated: `MessageGraph`).

---

## 8. Syntax & Code Explanations

From [code/01_input_output_schema.py](./code/01_input_output_schema.py):

```python
class InputState(TypedDict):
    question: str


class OutputState(TypedDict):
    answer: str


class OverallState(InputState, OutputState):
    internal_notes: str
    confidence: float


builder = StateGraph(
    OverallState,
    input_schema=InputState,
    output_schema=OutputState,
)
```

- Using `class OverallState(InputState, OutputState):` avoids duplicating `question` and `answer` across schemas while cleanly adding internal fields `internal_notes` and `confidence`.
- `think(state: InputState)` declares it only needs `question`—keeping its dependency surface minimal.
- `respond(state: OverallState)` reads `question` and `confidence` to compute `answer`.
- At `END`, LangGraph strips everything except `answer`.

---

## 9. Step-by-Step Implementation

1. **Define `InputState`** with only the fields callers truly must provide.
2. **Define `OutputState`** with only the fields callers should receive.
3. **Define `OverallState`** inheriting from both (or declaring the full union) and add private working keys.
4. *(Optional)* Define **private inter-node schemas** for nodes passing temporary scratchpad data.
5. **Construct `StateGraph(OverallState, input_schema=InputState, output_schema=OutputState)`**.
6. **Verify filtering** by asserting internal keys are absent from `app.invoke(...)` output.

---

## 10. Practical Example (`langgraph>=1.0.0`) — Including Private Node Schema

```python
from typing import Any, TypedDict
from langgraph.graph import END, START, StateGraph


class InputState(TypedDict):
    question: str


class OutputState(TypedDict):
    answer: str


class PrivateState(TypedDict):
    scratchpad: str


class OverallState(InputState, OutputState):
    confidence: float


def draft_reasoning(state: InputState) -> PrivateState:
    return {"scratchpad": f"Key points for: {state['question']}"}


def score_reasoning(state: PrivateState) -> dict[str, Any]:
    # Reads `scratchpad` strictly via the private schema.
    return {"confidence": 0.91}


def finalize(state: OverallState) -> OutputState:
    return {"answer": f"Grounded reply (conf={state['confidence']:.2f})"}


builder = StateGraph(
    OverallState,
    input_schema=InputState,
    output_schema=OutputState,
)
builder.add_node("draft", draft_reasoning)
builder.add_node("score", score_reasoning)
builder.add_node("finalize", finalize)
builder.add_edge(START, "draft")
builder.add_edge("draft", "score")
builder.add_edge("score", "finalize")
builder.add_edge("finalize", END)

app = builder.compile()
print(app.invoke({"question": "What are private schemas?"}))
```

---

## 11. Expected Output

> **Illustrative Output** (since `langgraph` is not preinstalled in this audit environment; run locally with `langgraph>=1.0.0`):

For `01_input_output_schema.py`:
```text
{'answer': "Answer to 'Why separate input and output schemas?' (confidence=0.92)."}
```
*(Notice both `internal_notes` and `confidence` are completely filtered out of the returned dictionary.)*

---

## 12. Real-World Applications

- **RAG Services:** Accept `{"query": "..."}`, internally hold retrieved chunks, reranker scores, and citations, and return `{"answer": "...", "sources": [...]}`.
- **Moderation & Guardrails:** Compute internal risk scores and policy flags without leaking raw heuristic scores to end users.
- **Multi-Agent Subgraphs:** Encapsulate each sub-agent's internal loop counters, drafts, and tool traces behind a narrow public contract.
- **API Gateways:** Combine Pydantic `input_schema` validation with a trimmed JSON `output_schema` matching a REST response contract.

---

## 13. Advantages & Limitations

### Advantages
- Dramatic clarity on public vs private contracts.
- Protects internal implementation details from accidental API leakage.
- Allows mixing `TypedDict`, `dataclass`, and Pydantic schemas cleanly.
- Simplifies node testing by narrowing each node's input type signature.

### Limitations
- Slightly more boilerplate (multiple schema classes to maintain).
- Remember that `output_schema` only filters the **returned value** from `.invoke()`—internal keys remain visible inside checkpointer snapshots and `stream_mode="updates"` traces (which is great for debugging, but keep secrets out of state!).
- Over-fragmenting into too many tiny private schemas can reduce readability if not clearly named.

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Using deprecated `StateGraph(State, input=In, output=Out)` | Deprecation warnings on LangGraph `>=1.0.0` | Use `input_schema=In, output_schema=Out`. |
| Expecting `output_schema` to hide sensitive API keys from checkpointers | Secrets still stored inside checkpoint DB | Never put secrets in state; pass them via `context_schema` or environment variables. |
| Missing a key from `output_schema` that callers need | Field unexpectedly disappears from `.invoke()` result | Add the key explicitly to `OutputState`. |
| Node writes a private key not declared in any schema | Key is silently ignored and missing downstream | Declare the key in `OverallState` or in a private schema registered on a node's type hint / `add_node(..., input_schema=...)`. |
| Passing internal keys in `.invoke({...})` expecting them to bypass `input_schema` | Extra keys filtered out on entry | Add the key to `InputState` if callers genuinely must supply it. |

---

## 15. Best Practices

1. **Use inheritance (`class OverallState(InputState, OutputState)`)** to avoid duplicating shared key declarations and reducers.
2. **Always use explicit `input_schema` / `output_schema` / `context_schema` kwargs** in LangGraph `>=1.0.0`.
3. **Never confuse `output_schema` filtering with security redaction**—sensitive credentials never belong in graph state.
4. **Reserve private schemas for genuine internal phases** (e.g., `RetrievalScratchpad`, `GradingState`) to keep code maintainable.
5. **Pair with Pydantic `input_schema`** when your graph faces untrusted external callers.

---

## 16. Comparison with Related Concepts

| Approach | Caller Inputs Filtered? | Outputs Filtered? | Internal Scratchpads Hidden? | Runtime Dependencies? |
| :--- | :---: | :---: | :---: | :---: |
| Single `OverallState` | No | No | No | Avoid (use `context_schema`) |
| `input_schema` + `output_schema` | Yes | Yes | Yes (from `.invoke()` return) | No |
| Private Inter-Node Schema | N/A | Yes | Yes (scoped to specific nodes) | No |
| `context_schema` | Separate (`context=...`) | Never returned | Never persisted in checkpoints | Yes (ideal!) |

---

## 17. Key Takeaways

- Multiple state schemas let you keep public input/output contracts crisp while nodes freely use internal working fields.
- In LangGraph `>=1.0.0`, always use `input_schema`, `output_schema`, and `context_schema`.
- Private schemas scope internal intermediate data to specific nodes without polluting public APIs.
- Output filtering affects `.invoke()` return values; checkpointers still persist full internal state for debugging and replay.

---

## 18. Interview Questions & Answers

**Q1: How do you hide internal scratchpad fields from a graph's public return value in LangGraph `>=1.0.0`?**
> Define a narrow `OutputState` containing only the public fields and pass `output_schema=OutputState` to `StateGraph(OverallState, input_schema=InputState, output_schema=OutputState)`.

**Q2: What changed between older LangGraph versions and `>=1.0.0` for `StateGraph` schema arguments?**
> `input`, `output`, and `config_schema` were replaced by the explicit keyword arguments `input_schema`, `output_schema`, and `context_schema`.

**Q3: Does `output_schema` stop internal fields from being saved in a checkpointer?**
> No. `output_schema` filters what `.invoke()` returns to the caller at `END`, while checkpointers still persist all internal channel values so time-travel, replay, and debugging remain intact. Secrets should never be stored in state.

**Q4: How can two adjacent nodes pass a temporary field between each other without adding it to `InputState` or `OutputState`?**
> Define a private schema (e.g., `PrivateState(TypedDict)`), return that field from the first node, and annotate the second node's input parameter with `PrivateState` (or pass `input_schema=PrivateState` to `add_node`). LangGraph automatically registers the private channel internally while excluding it from public boundaries.

**Q5: Can `input_schema` be a Pydantic `BaseModel` while `OverallState` and `OutputState` are `TypedDict`?**
> Yes. Mixing schema styles lets you run strict runtime validation once at the graph entry boundary while keeping internal super-steps lightweight and fast.

**Q6: Why is `class OverallState(InputState, OutputState):` a good pattern?**
> It enforces DRY (single definition for shared fields and any `Annotated` reducers) and guarantees `InputState` and `OutputState` stay structurally aligned with `OverallState`.

---

## 19. Official Documentation & References

- [Input/Output & Private Schemas](https://docs.langchain.com/oss/python/langgraph/graph-api#define-input-and-output-schemas)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

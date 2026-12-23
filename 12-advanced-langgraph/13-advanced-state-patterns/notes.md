# Notes — Advanced State Patterns

> Module: **12 — Advanced LangGraph** | Subtopic: **13 — Advanced State Patterns**

---

## 1. Introduction

As LangGraph apps grow past 5–6 nodes, a single giant `State` dictionary becomes a magnet for bugs: callers must guess which keys are inputs vs. outputs, internal debugging tokens leak into API responses, and embedding a subgraph forces parent and child to share identical key names forever. **Advanced state patterns** apply information hiding and interface contracts directly to `StateGraph`.

## 2. What Is the Concept

LangGraph `>=1.0.0` lets a single graph declare **distinct schemas for distinct boundaries**:

1. **Public Boundary (`input_schema` & `output_schema`):** Strictly defines what callers pass in and what `invoke()` returns, hiding internal scratchpads, counters, and intermediate drafts.
2. **Private Internal State:** Nodes can declare *narrower or disjoint* `TypedDict` parameter/return types to communicate private fields internally without polluting `input_schema`/`output_schema` (or even `OverallState` when declared as a node's typed input).
3. **Subgraph Adapter Mapping:** Embed a reusable subgraph with its **own independent state schema** by wrapping it inside a parent node that translates `parent_state → sub_input`, invokes the subgraph, and maps `sub_output → parent_delta`.
4. **Lifecycle Resets (`Overwrite`):** Cleanly clear phase-specific reducer lists when transitioning between workflow phases (e.g., planning → execution → synthesis).

## 3. Why It Is Important

- **Clean API Contracts:** External callers only pass `{"question": "..."}` and receive `{"answer": "...", "confidence": 0.9}`—never `{"raw_docs": ..., "scratchpad": ..., "retry_count": ...}`.
- **Reusable Subgraphs:** A retrieval subgraph or safety-check subgraph can be plugged into five different parent graphs without forcing all five parents to adopt the subgraph's internal field names.
- **Safer Refactoring:** Changing internal scratchpad keys inside a graph never breaks downstream API clients.
- **Zero Accidental Coupling:** Private keys cannot leak into final responses or unrelated nodes' signatures.

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`input_schema`** | Schema filtering/validating keys accepted by `graph.invoke(input)`. |
| **`output_schema`** | Schema projecting only public keys into the return value of `graph.invoke(...)`. |
| **`OverallState`** | Union/superset state schema backing internal channels shared across the graph. |
| **Private State** | Node-scoped `TypedDict` containing internal intermediate keys omitted from `input_schema`/`output_schema`. |
| **Subgraph Adapter** | Thin parent node mapping disjoint schemas between parent graph and compiled subgraph. |
| **`Overwrite`** | `langgraph.types.Overwrite(value)` replacing a reducer-backed field cleanly across workflow phases. |

## 5. How It Works Internally

1. When you call `StateGraph(OverallState, input_schema=InputState, output_schema=OutputState)`:
   - LangGraph registers channels for the **union** of keys declared across `OverallState`, `input_schema`, `output_schema`, and any node-specific input type annotations.
   - At **entry (`START`)**, only keys in `input_schema` are exposed/expected from the caller.
   - At **exit (`END`)**, Pregel filters the final state snapshot down strictly to keys defined in `output_schema` before returning it to the caller (note: full internal keys remain visible inside checkpoints for debugging/time travel!).
2. For **private node-to-node state**, if Node A returns `{"internal_score": 0.88}` and Node B annotates `state: PrivateState` (containing `internal_score`), LangGraph creates an internal channel for `internal_score` automatically without requiring it in `input_schema` or `output_schema`.
3. For **disjoint subgraphs**, wrapping `sub.invoke(sub_in)` inside a parent node isolates the subgraph completely—its internal channels live inside its own namespace, and only the explicitly mapped output dict merges back into the parent.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    CALLER_IN(["Caller Input\nInputState {question}"]) --> N1["analyze_node\nwrites PrivateState {normalized, tokens}"]
    N1 --> N2["sub_adapter_node\nmaps -> SubInput {text}\ncalls Subgraph"]
    subgraph SUB["Reusable Subgraph (Disjoint Schema)"]
        S1["sub_score"] --> S2["sub_format"]
    end
    N2 --> SUB
    SUB --> N2
    N2 --> N3["finalize_node\nresets temp via Overwrite"]
    N3 --> CALLER_OUT(["Caller Output\nOutputState {answer, confidence}"])
```

## 7. Important APIs, Classes, Methods & Parameters

- **`StateGraph(state_schema, input_schema=..., output_schema=..., context_schema=...)`**:
  - Replaces older `input=` / `output=` parameter aliases (still seen in legacy `0.x` snippets).
- **Private Node Annotations**:
  - `def producer(state: InputState) -> PrivateScratch:` — creates private channels automatically.
  - `def consumer(state: PrivateScratch) -> OutputState:` — reads only what it needs.
- **`Overwrite(value)`** (`langgraph.types`): Cleanly clears/replaces reducer-backed scratch lists between stages.
- **`typing.NotRequired` / `total=False`**: Marks optional keys cleanly on `TypedDict` schemas.
- **Note on Checkpoints & Streaming:** `output_schema` filters the final `invoke()` return value; internal keys remain inspectable in `get_state(config)` for debugging!

## 8. Syntax & Code Explanations

```python
from typing import Annotated, TypedDict
import operator
from langgraph.graph import StateGraph, START, END
from langgraph.types import Overwrite

class InputState(TypedDict):
    question: str

class OutputState(TypedDict):
    answer: str
    confidence: float

class PrivateState(TypedDict):
    # Exists ONLY internally; never part of caller input/output contracts
    normalized: str
    scratch_notes: Annotated[list[str], operator.add]

class OverallState(InputState, OutputState, PrivateState):
    pass

builder = StateGraph(
    OverallState,
    input_schema=InputState,
    output_schema=OutputState,
)
```

- External callers invoke `graph.invoke({"question": "What is Pregel?"})` and receive **only** `{"answer": ..., "confidence": ...}`—neither `normalized` nor `scratch_notes` leaks into the API response.
- Notice `context_schema=...` composes seamlessly alongside `input_schema`/`output_schema` for read-only dependencies!

## 9. Step-by-Step Implementation

1. Start by defining your **minimal public API**: `InputState` and `OutputState`.
2. Define internal scratchpad/private keys separately in `PrivateState` (or `OverallState` inheriting them).
3. Construct `StateGraph(OverallState, input_schema=InputState, output_schema=OutputState, context_schema=...)`.
4. For any reusable subgraph with a different schema, write a concise **adapter node** translating inputs in and selected outputs out (passing `context`/`config` naturally inside LangGraph).
5. Use **`Overwrite([])`** when transitioning phases if a reducer-backed scratch list should reset cleanly.
6. Assert exact key sets (`set(result.keys()) == {"answer", "confidence"}`) in unit tests so internal keys can never leak silently.

## 10. Practical Examples

See the complete offline runnable script at [`code/01_advanced_state_patterns.py`](./code/01_advanced_state_patterns.py), which demonstrates:

1. Strict **`input_schema`** and **`output_schema`** filtering on `StateGraph`.
2. Internal **private state** channels (`normalized`, `scratch_notes`) hidden from callers yet inspectable in checkpoints (`get_state`).
3. Embedding a **reusable subgraph with a completely disjoint schema** via an adapter node.
4. Clearing internal reducer-backed scratch notes cleanly via **`Overwrite([])`** during finalization.

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in this audit environment).

```text
=== Advanced State Patterns Demo ===
Output keys (strictly OutputState): ['answer', 'confidence']
Output payload: {'answer': 'Answer for: WHAT IS PREGEL?', 'confidence': 0.92}
Checkpoint internal normalized='what is pregel?' | scratch_notes=[] (cleared via Overwrite)
All advanced state pattern assertions passed.
```

## 12. Real-World Applications

- **Production Microservice APIs:** Guarantee stable JSON request/response shapes for frontend clients while evolving internal multi-agent reasoning steps freely.
- **Modular Agent Libraries:** Share reusable subgraphs (PII redaction, fact-checking, SQL generation) across teams without forcing identical parent state schemas.
- **Multi-Phase Research Agents:** Use `Overwrite` to wipe per-subquery scratchpads cleanly before launching the next phase.
- **Privacy & Data Minimization:** Ensure raw retrieved PII or chain-of-thought drafts stay out of `output_schema` responses.

## 13. Advantages & Limitations

**Advantages**
- Strong boundary contracts between callers, graphs, nodes, and subgraphs.
- Easy to compose independently authored subgraphs via adapter nodes.
- Cleaner node signatures—each node declares only the slice of state it touches.

**Limitations**
- More boilerplate `TypedDict` classes for very small (2–3 node) graphs.
- `output_schema` hides keys from the `invoke()` return value, *not* from the checkpointer—sensitive secrets still belong in `context_schema`, not `PrivateState`.
- Subgraph adapter nodes hide internal subgraph streaming slightly less directly unless the subgraph is invoked cleanly with `subgraphs=True` (when mounted directly with shared keys).

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| Using legacy `StateGraph(State, input=..., output=...)` | Deprecation warning in `>=1.0.0` | Use `input_schema=` and `output_schema=`. |
| Storing secrets in `PrivateState` thinking it's invisible | Secrets are still written to the checkpointer DB! | Store secrets/credentials in `context_schema` (`runtime.context`), never in state. |
| Expecting `get_state(config).values` to contain only `output_schema` keys | Internal keys appear in snapshots | Remember `output_schema` filters the *caller return value*; checkpoints hold full internal state. |
| Mounting a disjoint subgraph directly with `add_node("sub", subgraph)` | Input/output keys fail to map | Wrap the subgraph in a thin adapter node translating schemas explicitly. |
| Returning `{"scratch": []}` on an `operator.add` field to reset it | Leaves old items untouched | Use `Overwrite([])` from `langgraph.types`. |

## 15. Best Practices

- **Define `input_schema` and `output_schema` early** for any graph exposed behind an API.
- **Never put secrets in `PrivateState`**—use `context_schema` instead.
- **Use adapter nodes for disjoint subgraphs** so teams can evolve schemas independently.
- **Assert exact output keys** in automated tests to catch accidental schema drift.
- **Keep `State` flat where practical**; avoid deeply nested mutable dicts that complicate reducers and diffing.

## 16. Comparison with Related Concepts

| Pattern | Visible to Caller? | Persisted in Checkpoints? | Best For |
| :--- | :---: | :---: | :--- |
| **`input_schema` / `output_schema`** | **Yes (contract)** | Yes | Public API boundaries |
| **`PrivateState`** | No | Yes | Internal node-to-node scratch data |
| **Subgraph Adapter** | No | Parent maps chosen fields | Reusable modules with disjoint schemas |
| **`context_schema` / `Runtime`** | Input-only (`context=`) | **No** | Secrets, DB clients, tenant config |

## 17. Key Takeaways

1. Use **`input_schema`** and **`output_schema`** (`>=1.0.0`) to enforce strict public contracts on `StateGraph`.
2. Private state channels keep internal scratchpads out of caller payloads while remaining debuggable in checkpoints.
3. Wrap subgraphs with **disjoint schemas** in thin adapter nodes for clean modular reuse.
4. Use **`Overwrite`** from `langgraph.types` to clear reducer-backed phase scratchpads cleanly.
5. Remember: **private state is still checkpointed**—secrets always belong in `context_schema` (`runtime.context`).

## 18. Interview Questions & Answers

1. **Q: How do `input_schema` and `output_schema` behave with respect to checkpointing?**
   **A:** They define the external input/output contract for callers (`invoke`/`stream`). Internally, Pregel still persists all working/private state keys inside the checkpointer so time travel and debugging see the complete picture.

2. **Q: Can you safely store an API key in `PrivateState` since it's excluded from `output_schema`?**
   **A:** No—`PrivateState` is still serialized and stored by the checkpointer. Always pass secrets, tokens, and live clients via `context_schema` and `runtime.context`, which are excluded from checkpoints.

3. **Q: When should you wrap a subgraph in an adapter node instead of adding it directly via `add_node("sub", subgraph)`?**
   **A:** Whenever the parent graph and subgraph have **different/disjoint state schemas**. The adapter node translates parent keys to subgraph input and maps selected subgraph outputs back without forcing schema coupling.

4. **Q: What parameter names replaced `input=` and `output=` (and `config_schema=`) in `StateGraph` `>=1.0.0`?**
   **A:** `input_schema=`, `output_schema=`, and `context_schema=`.

5. **Q: How do you clear an internal `Annotated[list[str], operator.add]` scratchpad between phases without adding a custom sentinel?**
   **A:** Return `{"scratch_notes": Overwrite([])}` using `from langgraph.types import Overwrite`, which bypasses `operator.add` for that step.

## 19. Official Documentation & References

- [Use Graph API — Multiple Schemas & Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

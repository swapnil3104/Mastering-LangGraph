# Notes — Subgraphs

> Module: **04 — Workflows & Control Flow** | Subtopic: **07 — Subgraphs**

---

## 1. Introduction

Software engineering stays manageable because we decompose large programs into small, reusable modules with explicit interfaces. In LangGraph, **subgraphs** are the equivalent modularization tool: a compiled `StateGraph` can be embedded inside another `StateGraph` as a single node or invoked from inside a wrapper node.

Subgraphs are essential for multi-agent teams, reusable RAG pipelines, compliance gates, and complex hierarchical routing—letting different components evolve, be unit-tested in isolation, and maintain clean state boundaries.

---

## 2. What Is the Concept?

LangGraph supports **two primary patterns** for integrating a subgraph into a parent graph:

1. **Shared-State Subgraph (`add_node("sub", child_graph)`):**
   - The parent and child share at least one overlapping state key (often the same `TypedDict` keys).
   - You pass the compiled `child_graph` directly to `parent_builder.add_node("sub", child_graph)`.
   - LangGraph automatically passes matching keys into the child and merges matching output keys back into the parent.

2. **Transformed-State (Isolated) Subgraph (invoked inside a wrapper node):**
   - The child has a **completely different private state schema** with zero required key overlap.
   - A parent node explicitly maps `parent_state -> child_input`, calls `child_graph.invoke(child_input)`, and maps `child_output -> parent_update`.
   - Ideal for true encapsulation, black-box third-party agents, or preventing key collisions across teams.

---

## 3. Why It Is Important

- **Clean encapsulation:** Child scratchpad fields (intermediate searches, retry counters, raw prompts) never pollute the parent graph's state.
- **Reusability:** Build a `fact_check_subgraph` or `pii_redaction_subgraph` once and plug it into multiple workflows.
- **Independent testability:** Compile and unit-test each subgraph standalone before integrating it into the parent orchestrator.
- **Multi-agent team autonomy:** Each specialist agent can own its own subgraph, internal loop, and tools while agreeing only on a narrow parent handoff contract.
- **Hierarchical observability:** `graph.stream(..., subgraphs=True)` lets you inspect updates from both the parent and every nested namespace.

---

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **Parent Graph** | Outer `StateGraph` orchestrating high-level workflow phases. |
| **Subgraph (Child Graph)** | Compiled `StateGraph` embedded inside or invoked from a parent graph. |
| **Shared-State Integration** | Adding a compiled subgraph directly via `parent.add_node("name", child)` when state keys overlap. |
| **Wrapper / Adapter Node** | Normal Python node that translates schemas and calls `child.invoke(...)` for full isolation. |
| **`Command.PARENT`** | Target scope passed to `Command(goto=..., update=..., graph=Command.PARENT)` to jump directly from a child node to a node in the parent graph. |
| **`subgraphs=True`** | Argument to `stream()`/`astream()` yielding `(namespace_tuple, chunk)` pairs so nested steps are visible. |
| **Checkpointer Propagation** | By default, compiling only the **parent** with a checkpointer automatically propagates persistence down into child subgraphs. |

---

## 5. How It Works Internally

### Shared-State Subgraph Mechanics
When you write `parent.add_node("normalize_sub", compiled_norm_graph)`:
1. LangGraph inspects the channel mapping between `ParentState` and `NormState`.
2. Overlapping keys are passed from the parent snapshot into the subgraph.
3. The subgraph runs its own internal supersteps (`START -> ... -> END`).
4. Final values of overlapping keys are emitted back as the node's update to the parent state (respecting parent reducers!).

### Transformed-State Subgraph Mechanics
When a wrapper node runs `child_res = scoring_graph.invoke({"content": state["cleaned_text"]})`:
1. The child graph has its own isolated state channels (`content`, `raw_tokens`, `internal_score`, `grade`).
2. Nothing inside `scoring_graph` can overwrite or even read unrelated keys in `ParentState`.
3. The wrapper explicitly returns only `{"quality_score": child_res["score"], "quality_grade": child_res["grade"]}`.

### `Command.PARENT` Cross-Boundary Navigation
When a child subgraph is added as a node (`add_node("child", child)`), a node inside `child` can return:
```python
return Command(
    update={"escalation_reason": "manual review needed"},
    goto="human_review",
    graph=Command.PARENT,
)
```
This exits the child subgraph immediately, applies `update` to the **parent** graph's overlapping channels (reducers apply!), and jumps straight to `"human_review"` in the parent.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> IN["prepare_parent"]
    IN --> SUB1

    subgraph SUB1["Shared-State Subgraph: normalize_sub"]
        direction LR
        S1A["strip_whitespace"] --> S1B["lowercase_text"]
    end

    SUB1 --> WRAP["score_adapter_node<br/>(translates schema)"]

    subgraph SUB2["Isolated Subgraph: quality_sub"]
        direction LR
        S2A["tokenize"] --> S2B["compute_score"] --> S2C["assign_grade"]
    end

    WRAP -.->|"child.invoke(content)"| SUB2
    SUB2 -.->|"score, grade"| WRAP
    WRAP --> FIN["finalize_parent"]
    FIN --> E(["END"])
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Direct Subgraph Node (Shared Keys)
```python
norm_graph = norm_builder.compile()
parent_builder.add_node("normalize_sub", norm_graph)
```

### Wrapper Node (Different / Private Schemas)
```python
quality_graph = quality_builder.compile()

def run_quality_subgraph(state: ParentState) -> dict[str, object]:
    # Translate ParentState -> ChildState
    child_output = quality_graph.invoke({"content": state["text"]})
    # Translate ChildState -> ParentState update
    return {
        "score": child_output["score"],
        "grade": child_output["grade"],
        "trace": ["score_adapter_node"],
    }
```

### Streaming Nested Subgraphs
```python
for namespace, update in parent_graph.stream(input_data, stream_mode="updates", subgraphs=True):
    # namespace is () for parent, ('normalize_sub:<id>',) for child
    print(f"ns={namespace} update={update}")
```

### Subgraph-to-Parent Jump
```python
from langgraph.types import Command

def child_check(state: ChildState) -> Command[Literal["parent_escalation"]]:
    return Command(
        update={"shared_flag": True},
        goto="parent_escalation",
        graph=Command.PARENT,
    )
```

---

## 8. Syntax & Code Explanations

### Watch Out for Reducer Double-Appending in Shared-State Subgraphs!
Suppose **both** `ParentState` and `ChildState` declare:
```python
trace: Annotated[list[str], operator.add]
```
When the child graph starts, it receives the parent's existing `trace` (`["prepare"]`). Inside the child, nodes append `["child_a", "child_b"]` so child's final `trace` is `["prepare", "child_a", "child_b"]`. When the child merges back into the parent via `operator.add`, **if you aren't careful**, the parent receives `["prepare"] + ["prepare", "child_a", "child_b"]` = **duplicate `"prepare"`!**

How to avoid this cleanly:
- Keep reducer-backed audit keys separate (e.g., `child_trace` or private child keys translated by a wrapper node), **or**
- Do **not** include the parent's `operator.add` list in a shared-state child unless you want full history passed in and deduplicated, **or**
- Use a wrapper node that passes only the input payload and appends only the delta returned by the child.

This is one of the most important real-world subgraph gotchas!

---

## 9. Step-by-Step Implementation

1. **Identify cohesive sub-workflows** (e.g., preprocessing, scoring, research loop, validation suite).
2. **Choose integration mode:**
   - **Shared-state (`add_node("sub", child)`)** when parent and child naturally speak the same schema and you want seamless checkpoint propagation and `Command.PARENT`.
   - **Wrapper node (`child.invoke(...)`)** when you want strict encapsulation, zero accidental key collision, or independent reducer semantics.
3. **Compile and unit-test each subgraph standalone** before mounting it into the parent.
4. **Mount subgraphs in the parent graph** and wire surrounding edges normally.
5. **Inspect execution with `stream(..., subgraphs=True)`** to confirm nested nodes run in the expected order and namespace.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

See the full runnable offline example in [code/01_subgraphs.py](./code/01_subgraphs.py). It mounts:
- A **shared-state** `normalize_sub` subgraph directly via `parent.add_node("normalize_sub", normalize_graph)`.
- A **private/isolated** `quality_sub` subgraph invoked via a schema-translating adapter node so private keys (`tokens`, `raw_points`) never leak into `ParentState`.

---

## 11. Expected Output

> **Note:** Output below is **illustrative** (`langgraph` is not preinstalled in the audit environment; run `python code/01_subgraphs.py` with `langgraph>=1.0.0` to observe live output).

```text
=== Subgraphs Orchestration Result ===
Normalized text : 'langgraph subgraphs keep complex workflows modular and clean'
Score / Grade   : 100 / A
Parent keys     : ['grade', 'score', 'text', 'trace']

=== Subgraph Streaming (subgraphs=True) ===
  ns=()                                    -> {'prepare_parent': ...}
  ns=('normalize_sub:...',)                -> {'strip_whitespace': ...}
  ns=('normalize_sub:...',)                -> {'lowercase_text': ...}
  ns=()                                    -> {'normalize_sub': ...}
  ns=()                                    -> {'score_adapter': ...}
  ns=()                                    -> {'finalize_parent': ...}

All assertions passed.
```

*(Note: Direct child graphs added via `add_node` emit nested namespace tuples automatically in `subgraphs=True`. Wrapper-invoked subgraphs also emit nested namespaces when invoked cleanly inside LangGraph's runnable context, or run fully encapsulated as a black box.)*

---

## 12. Real-World Applications

- **Multi-agent supervisor systems:** Parent supervisor delegates to independent `research_subgraph`, `coding_subgraph`, and `review_subgraph` teams.
- **Reusable RAG pipeline:** Same `retrieve -> rerank -> cite` subgraph shared across QA, summarization, and report-generation apps.
- **Hierarchical routing:** Department sub-routers packaged as self-contained subgraphs owned by separate engineering teams.
- **Isolated human-in-the-loop sub-flows:** Encapsulate multi-step approval/escalation workflows without cluttering the parent state.
- **Batch worker subgraphs:** Combine `Send` (Topic 09) with a subgraph worker for multi-step per-item processing.

---

## 13. Advantages & Limitations

### Advantages
- **Modularity & reuse:** Build once, compose across multiple parent workflows.
- **State encapsulation:** Private-schema subgraphs prevent accidental key pollution and naming collisions.
- **Independent development & testing:** Test subgraphs standalone with tiny fixture dicts.
- **Seamless observability:** Built-in `subgraphs=True` streaming and checkpointer propagation.

### Limitations
- **Double-append reducer hazard:** Shared `operator.add` keys can duplicate existing parent items if copied into and reduced back from a shared-state subgraph.
- **Extra schema-mapping boilerplate:** Transformed-state subgraphs require a small adapter node.
- **Over-fragmentation risk:** Splitting trivial 1-node helpers into subgraphs adds indirection with little benefit.

---

## 14. Common Mistakes & Troubleshooting

1. **Duplicate entries in shared `Annotated[list[...], operator.add]` fields:**
   - Remember: a shared-state subgraph receives the parent's full list and emits its full list back to the parent's reducer! Use a wrapper node, a separate key, or avoid sharing `operator.add` logs directly.
2. **Expecting `Command.PARENT` to work without `graph=Command.PARENT`:**
   - Inside a subgraph node, `Command(goto="parent_node")` looks inside the **child** graph and fails. You must pass `graph=Command.PARENT`.
3. **Compiling subgraphs with a separate checkpointer unnecessarily:**
   - In most apps, pass the checkpointer **only** when compiling the parent graph—LangGraph propagates it automatically (unless you specifically want independent child memory via `checkpointer=True`).
4. **Key mismatch in shared-state subgraphs:**
   - If the child expects `raw_text` and the parent stores `text`, nothing is transferred. Either align the key names or use a wrapper node.
5. **Forgetting `subgraphs=True` when debugging:**
   - Without `subgraphs=True`, `parent.stream()` shows only the outer node update once the entire subgraph finishes.

---

## 15. Best Practices

- **Prefer wrapper nodes (transformed state)** when parent and child belong to different domains/teams or contain internal reducer lists.
- **Use shared-state subgraphs (`add_node("sub", child)`)** when both graphs share a cohesive schema and you want `Command.PARENT` handoffs.
- **Unit-test every subgraph standalone** before composing it into the parent.
- **Pass the checkpointer to the parent graph only** (default propagation) unless isolated per-subgraph memory is explicitly required.
- **Document the input/output contract** of every subgraph using `input_schema`/`output_schema` or clear TypedDict definitions.

---

## 16. Comparison with Related Concepts

| Mechanism | Schema Coupling | Checkpointer | Reuse | Best Used When |
| :--- | :--- | :--- | :--- | :--- |
| **Plain function helper** | Python args/return | None inside helper | High | Pure logic with no internal branching/loops |
| **Shared-state subgraph** | Shared key names | Inherited from parent | Medium | Tightly related sub-pipeline or `Command.PARENT` jumps |
| **Transformed-state subgraph** | Explicit adapter mapping | Inherited when invoked inside node | High | Independent team modules, private scratchpad state |

---

## 17. Key Takeaways

- Subgraphs let you compose large LangGraph applications from modular, independently testable graphs.
- Use **shared-state** (`parent.add_node("sub", child)`) for overlapping schemas and `Command.PARENT` jumps; use **wrapper nodes** for full schema isolation.
- Watch out for the **reducer double-append trap** when sharing `Annotated[list[...], operator.add]` keys across parent and child.
- Use `stream(..., subgraphs=True)` to observe nested execution steps and namespaces.

---

## 18. Interview Questions & Answers

**Q1. What are the two ways to integrate a compiled subgraph into a parent `StateGraph`?**  
(1) **Shared-state subgraph:** Pass the compiled subgraph directly to `parent.add_node("name", child)` when parent and child share overlapping state keys. (2) **Transformed-state subgraph:** Call `child.invoke(mapped_input)` inside a regular parent wrapper node when schemas are completely different or strict isolation is needed.

**Q2. What happens when both a parent graph and a shared-state subgraph define `messages: Annotated[list, operator.add]`?**  
Because the parent passes the existing list into the child and then reduces the child's returned list back via `operator.add`, naive list concatenation can duplicate items that were already present before the subgraph started. Mitigate this by using a deduplicating/ID-aware reducer (like `add_messages`) or returning only newly produced items via a wrapper node.

**Q3. How does a node inside a child subgraph jump directly to a node in the parent graph?**  
Return `Command(update={...}, goto="parent_node_name", graph=Command.PARENT)` (for a shared-state subgraph added via `add_node`). Note that `update` keys must also match the parent schema (and respect parent reducers).

**Q4. How do you observe node-by-node execution inside nested subgraphs while streaming?**  
Pass `subgraphs=True` to `parent_graph.stream(input_data, stream_mode="updates", subgraphs=True)`. Each yielded item is a `(namespace, chunk)` tuple identifying whether the update came from the parent `()` or a nested subgraph.

**Q5. Should you attach a checkpointer to every subgraph when compiling a parent graph?**  
No—normally compile only the **top-level parent graph** with a checkpointer; LangGraph propagates checkpointing automatically to embedded subgraphs.

---

## 19. Official Documentation & References

- [Using Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

# Notes — Beginner Exercises

> **Module:** `16 — Practice & Assessments` | **Lesson:** `01 — Beginner Exercises`  
> **Runtime Target:** `langgraph >= 1.0.0`, `python >= 3.11`

---

## 1. Introduction

Beginner exercises turn passive understanding of LangGraph's core primitives into automatic engineering intuition. Instead of reaching immediately for LLMs or multi-agent frameworks, every drill here uses **deterministic Python nodes** so you can verify state transitions, reducers, and routing rules with 100% precision.

## 2. What Is the Concept?

This track focuses on the **foundational graph loop**:

1. Declaring a typed state schema (`TypedDict`).
2. Writing pure node functions returning partial `dict` deltas.
3. Wiring static edges (`START` → nodes → `END`) and conditional branches.
4. Attaching basic reducers (`Annotated[list[str], operator.add]`).
5. Compiling and invoking graphs with `assert`-based verification.

## 3. Why Is It Important?

Even the most complex agentic RAG or multi-agent supervisor system in production fails for **fundamental** reasons: an uninitialized state key, a node returning `None` instead of a dict, a missing `END` edge, or an overwrite overwriting a list meant to accumulate. Mastering these drills eliminates 80% of early debugging friction.

## 4. Core Concepts and Terminology

| Concept | Meaning | Beginner Pitfall |
| :--- | :--- | :--- |
| **`StateGraph`** | Mutable builder defining schema, nodes, and edges | Calling `.invoke()` before `.compile()` |
| **Partial Update** | Node returns only keys it modifies (e.g., `{"score": 1}`) | Returning `None` or mutating `state` in place |
| **`START` / `END`** | Sentinels marking graph entry and termination | Forgetting a terminal edge to `END` |
| **Reducer** | Merge rule attached via `Annotated[T, fn]` | Overwriting audit logs instead of appending |
| **Conditional Edge** | Runtime router function choosing the next node key | Returning a key missing from `path_map` |

## 5. How It Works Internally

When `builder.compile()` runs, LangGraph validates that:
- Every referenced node name is registered.
- Every node is reachable from `START` (otherwise compilation warns or fails on invalid topology).
- Every key in `State` maps to a channel (`LastValue` by default, or `BinaryOperatorAggregate` when annotated with a reducer).

During `invoke()`, execution advances in **super-steps**: active nodes read the committed snapshot, return partial updates, LangGraph applies channel reducers atomically, and outgoing edges schedule the next super-step until `END` is reached.

## 6. Architecture and Execution Flow

```mermaid
flowchart LR
    S(["START"]) --> N["normalize_text"]
    N --> C{"classify_length"}
    C -->|short| SH["tag_short"]
    C -->|long| LG["tag_long"]
    SH --> E(["END"])
    LG --> E
```

Each node receives the current snapshot of `TextState`, writes only the fields it owns, and appends an event label via `operator.add`.

## 7. Important APIs, Classes, Methods, and Parameters

| API | Import | Purpose |
| :--- | :--- | :--- |
| `StateGraph(schema)` | `langgraph.graph` | Create a stateful graph builder |
| `START`, `END` | `langgraph.graph` | Entry and exit sentinel constants |
| `add_node(name, fn)` | `StateGraph` method | Register a Python node callable |
| `add_edge(src, dst)` | `StateGraph` method | Connect static transitions |
| `add_conditional_edges(src, router, path_map)` | `StateGraph` method | Route dynamically after `src` completes |
| `compile()` | `StateGraph` method | Validate and build `CompiledStateGraph` |
| `invoke(input)` | `CompiledStateGraph` method | Run graph synchronously to completion |

## 8. Syntax and Code Explanations

```python
import operator
from typing import Annotated, Literal, TypedDict
from langgraph.graph import END, START, StateGraph


class TextState(TypedDict):
    raw_text: str
    cleaned_text: str
    category: str
    events: Annotated[list[str], operator.add]
```

- `raw_text`, `cleaned_text`, and `category` use default **overwrite** semantics (last write wins).
- `events` uses `operator.add`, so returning `{"events": ["normalized"]}` **appends** to existing events rather than replacing them.

## 9. Step-by-Step Implementation

1. Define the `TypedDict` schema with only the fields needed by the workflow.
2. Implement each transformation as a small, pure function taking `state` and returning a `dict`.
3. Write the routing function returning a `Literal[...]` string matching your `path_map`.
4. Instantiate `StateGraph(Schema)`, register nodes, wire `START`, conditional edges, and `END`.
5. Compile with `.compile()` and run deterministic `assert` checks covering every branch.

## 10. Practical Examples

See [`code/01_beginner_solutions.py`](./code/01_beginner_solutions.py) for three complete offline reference graphs:
1. **Text Normalization Pipeline** (linear sequence + reducer log).
2. **Score Classifier Router** (conditional branching across three tiers).
3. **Bounded Retry Counter** (simple cycle guaranteed to terminate).

## 11. Expected Output

*Illustrative output (requires `langgraph >= 1.0.0` installed):*

```text
[Drill 1] {'raw_text': '  Hello LangGraph!  ', 'cleaned_text': 'hello langgraph!', 'word_count': 2, 'events': ['normalize', 'count_words']}
[Drill 2] {'score': 88, 'grade': 'B', 'events': ['grade_B']}
[Drill 3] {'value': 3, 'target': 3, 'events': ['step_1', 'step_2', 'step_3']}
All beginner drills passed!
```

## 12. Real-World Applications

- Request preprocessing pipelines (strip whitespace, redact PII, detect language).
- Tiered support ticket triage (`billing`, `technical`, `general`).
- Input validation gates before invoking expensive LLM calls.

## 13. Advantages and Limitations

- **Advantages:** Fast execution, zero API cost, easy to reason about, trivial to unit test.
- **Limitations:** Beginner drills omit persistence, async streaming, retries, and tool calling—covered in Modules 05–12.

## 14. Common Mistakes and Troubleshooting

1. **Forgetting to return a dict:** Returning `state["x"] = 1` without `return {...}` fails with a type error. Always return a partial `dict`.
2. **Mutating lists in place:** `state["events"].append("x")` bypasses reducer semantics and can corrupt snapshots. Return `{"events": ["x"]}` instead.
3. **Unbounded loop:** A cycle without a counter or exit condition hits `GraphRecursionError` after 25 super-steps.
4. **Mismatched route keys:** Returning `"high"` when `path_map` only defines `"High"` raises a routing error. Use `Literal[...]` annotations and explicit `path_map` dicts.

## 15. Best Practices

- Keep node functions short and single-purpose.
- Separate routing decisions from state mutation when clarity matters.
- Test every conditional branch explicitly (e.g., boundary values like `score=59`, `score=60`, `score=90`).
- Use `START` and `END` edges rather than legacy `set_entry_point` / `set_finish_point`.

## 16. Comparison with Related Concepts

| Pattern | Control Flow | Best Fit |
| :--- | :--- | :--- |
| Plain Python function | Fixed imperative code | Trivial 2-step script with no reuse or inspection |
| Linear `StateGraph` | Declarative static edges | Foundation for adding branches, tracing, and memory later |
| Conditional `StateGraph` | Runtime branching on state | Triage, validation gates, fallback paths |

## 17. Key Takeaways

- Always start from the **state schema**: clear keys make nodes obvious.
- Nodes return **deltas**; reducers handle **merging**.
- Deterministic offline tests should pass before adding any LLM.

## 18. Interview Questions and Answers

1. **Q: Why should nodes return partial dicts instead of mutating `state` directly?**  
   **A:** LangGraph applies updates per channel using reducers and checkpoints state after every super-step. Returning pure deltas preserves immutability, enables parallel writes with reducers, and guarantees accurate checkpoint history.
2. **Q: What happens if two parallel nodes return updates to the same unannotated key?**  
   **A:** LangGraph raises `InvalidUpdateError` because a default `LastValue` channel cannot accept multiple writes in a single super-step. Add a reducer (`Annotated[T, fn]`) or write to distinct keys.
3. **Q: Why is `add_edge(START, "a")` preferred over `set_entry_point("a")`?**  
   **A:** `START` and `END` unify static edges, fan-out from entry, and conditional entry routing under one consistent API.
4. **Q: How does `Literal[...]` help on a conditional router?**  
   **A:** It documents valid destinations for type checkers and helps `get_graph().draw_mermaid()` render every possible outgoing branch accurately.
5. **Q: What is the default safety cap for cyclic graphs in LangGraph?**  
   **A:** `recursion_limit=25` super-steps per run, overridable via `config={"recursion_limit": N}`.

## 19. Official Documentation and References

- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub](https://github.com/langchain-ai/langgraph)

# Notes — Unit Testing

> Module: **14 — Testing & Observability** | Lesson: **01 — Unit Testing**

## 1. Introduction

LangGraph workflows look different from traditional CRUD services, yet the majority of bugs inside production graphs still originate in plain Python logic: malformed state updates, off-by-one routing thresholds, buggy list reducers, or missing keys when a node handles partial inputs. **Unit testing** isolates those building blocks so they run offline in milliseconds, deterministically, and without API keys.

## 2. What Is the Concept

In LangGraph, unit testing means invoking individual **node functions**, **conditional edge routers**, **custom state reducers**, and **`Command`-returning handlers** directly with constructed state dictionaries—bypassing external LLMs, databases, network calls, and (in most cases) checkpointers.

## 3. Why It Is Important

- **Speed & fast feedback:** Pure function tests execute in milliseconds inside `pytest`, making TDD and pre-commit checks effortless.
- **Pinpoint diagnostics:** When a router misclassifies `"double charge"`, the test fails on the exact function and line rather than surfacing a vague end-to-end answer mismatch.
- **Zero cost & determinism:** Unit tests require no API keys, zero token spend, and never fail because of provider latency or rate limits.
- **Refactoring safety:** Strong unit contracts allow you to reorganize graph topology while keeping business logic invariants locked down.

## 4. Core Concepts & Terminology

- **Node function:** A Python callable `(state: State) -> dict` (or `Command`) that returns a *partial state patch*, not necessarily the entire state dict.
- **Partial state patch:** The minimal dict returned by a node; LangGraph merges each key into the global state using that key's reducer (default: overwrite).
- **Conditional router:** A callable `(state: State) -> str` returning the next node key (often typed with `Literal[...]`).
- **Reducer:** A binary function `(existing, update) -> merged` attached via `Annotated[T, reducer]`, such as `operator.add` or `add_messages`.
- **`Command` contract:** `Command(update=..., goto=...)`, allowing a node to emit both a state mutation and an explicit routing target atomically.
- **Dependency injection:** Passing LLM clients, retrievers, or clocks as parameters (or via factory functions / `RunnableConfig` runtime context) so unit tests substitute fakes cleanly.

## 5. How It Works Internally

When LangGraph runs a compiled `StateGraph`, each super-step:
1. Reads the current merged state.
2. Invokes ready nodes with that state snapshot.
3. Validates and merges returned partial updates through each channel's reducer.
4. Evaluates conditional edge routers or `Command.goto` destinations.

Because steps (2), (3), and (4) are standard Python function calls, unit tests can invoke them directly with minimal `TypedDict` dictionaries (`total=False` makes partial fixtures concise) and verify the exact contract before wiring them into `StateGraph`.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    T["pytest Test Case"] --> N["Direct Node Call: normalize_ticket(state)"]
    T --> R["Direct Router Call: route_ticket(state)"]
    T --> D["Direct Reducer Call: merge_tags(old, new)"]
    T --> C["Command Check: escalate_with_command(state)"]
    N --> A1["Assert partial state patch and exceptions"]
    R --> A2["Assert Literal target node name"]
    D --> A3["Assert dedupe, order, and None safety"]
    C --> A4["Assert cmd.goto and cmd.update"]
    A1 --> S["Fast Offline Green Build"]
    A2 --> S
    A3 --> S
    A4 --> S
```

## 7. Important APIs / Classes / Methods / Parameters

| API / Tool | Module | Purpose in Unit Testing |
| :--- | :--- | :--- |
| `pytest` / `@pytest.mark.parametrize` | `pytest` | Run table-driven assertions across boundary inputs and edge cases. |
| `pytest.raises(ValueError)` | `pytest` | Verify input validation failures inside nodes. |
| `pytest-asyncio` (`@pytest.mark.asyncio`) | `pytest_asyncio` | Test `async def` nodes natively with `await`. |
| `StateGraph(State)` | `langgraph.graph` | Build uncheckpointed graphs for fast node-execution parity smoke tests. |
| `START`, `END` | `langgraph.graph` | Explicit entry and termination constants replacing legacy helper methods. |
| `Command(update=..., goto=...)` | `langgraph.types` | Inspect `.update` dict and `.goto` target directly in unit tests. |
| `InMemorySaver` | `langgraph.checkpoint.memory` | Optional lightweight checkpointer if a unit test exercises stateful config lookups. |

## 8. Syntax & Code Explanations

```python
from typing import Annotated, Literal
from typing_extensions import TypedDict
from langgraph.graph import END
from langgraph.types import Command

class TicketState(TypedDict, total=False):
    normalized_text: str
    priority: Literal["low", "medium", "high"]
    audit_log: Annotated[list[str], operator.add]

def escalate_with_command(state: TicketState) -> Command[Literal["__end__"]]:
    return Command(
        update={"escalated": True, "audit_log": ["escalated"]},
        goto=END,
    )
```

- Using `total=False` in `TypedDict` lets unit tests pass only the fields a node actually reads, avoiding bloated test fixtures.
- Asserting `isinstance(cmd, Command)`, `cmd.goto == END`, and `cmd.update["escalated"] is True` verifies routing and mutation without spinning up a runtime loop.

## 9. Step-by-Step Implementation

1. **Separate pure logic from I/O:** Keep normalization, parsing, scoring, and routing outside network wrappers.
2. **Write table-driven tests for nodes:** Cover normal inputs, empty/whitespace strings, missing optional keys, and exception paths.
3. **Test every router branch:** Use `@pytest.mark.parametrize` to confirm every `Literal` return target is reachable and fallback logic handles unexpected values.
4. **Verify custom reducers thoroughly:** Assert empty inputs, `None` values, duplicate elements, ordering invariants, and repeated merges.
5. **Check `Command` nodes directly:** Inspect both `.update` keys and `.goto` targets.
6. **Add one lightweight compiled parity test:** Compile `StateGraph` without external dependencies to confirm node names and conditional edge mappings match router outputs.

## 10. Practical Examples

See the complete runnable offline script at [code/01_unit_testing.py](./code/01_unit_testing.py). It demonstrates:
- `test_normalize_ticket_node`: patch assertions and `ValueError` validation.
- `test_classify_ticket_and_router`: business-rule classification and `route_ticket` checks.
- `test_custom_reducer_idempotence_and_order`: `merge_tags` deduplication and `None` safety.
- `test_command_node_contract`: verifying `Command(update=..., goto=END)`.
- `test_compiled_graph_node_execution_parity`: compiling `StateGraph` with `START`/`END` to prove wiring matches the unit contracts.

```bash
pytest 14-testing-and-observability/01-unit-testing/code/01_unit_testing.py
```

## 11. Expected Output

*Illustrative Output (when executed in an environment with `langgraph>=1.0.0` installed):*

```text
PASS: test_normalize_ticket_node
PASS: test_classify_ticket_and_router
PASS: test_custom_reducer_idempotence_and_order
PASS: test_command_node_contract
PASS: test_compiled_graph_node_execution_parity
All 5 unit tests passed.
```

## 12. Real-World Applications

- **Support triage & compliance routing:** Verify deterministic priority and escalation rules before calling an LLM.
- **RAG post-processing:** Unit-test citation extractors, chunk deduplicators, and score filters independently of vector stores.
- **Financial & policy workflows:** Lock down tax, refund, and threshold calculations with exhaustive parametrized cases.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Ultra-fast execution (milliseconds) | Does not catch missing edges or typoed node names unless paired with a compiled smoke test |
| Pinpoints exact failing logic | Does not verify reducer composition across multiple super-steps |
| Zero API cost and 100% deterministic | Cannot evaluate real LLM prompt quality or reasoning accuracy |
| Works seamlessly in offline CI | Requires clean separation between pure logic and external side effects |

## 14. Common Mistakes & Troubleshooting

- **Returning the whole mutated state instead of a partial dict:** Mutating `state["audit_log"].append(...)` directly breaks reducer semantics and causes duplicate entries when compiled. Always return *only* the delta (e.g., `{"audit_log": ["normalized"]}`).
- **Forgetting to test `None` or missing keys:** Downstream nodes often run conditionally when optional keys are absent. Use `.get(...)` safely and test sparse dicts.
- **Unmatched router return string:** Returning `"escalated"` when `add_conditional_edges` expects `"escalate"` raises a runtime error only when compiled—always pair router unit tests with a topology parity test.
- **Hard-coding LLM clients inside nodes:** Instantiating `ChatOpenAI()` inside a node body forces monkeypatching in every test. Inject dependencies via factory functions or runtime config.

## 15. Best Practices

- Keep node functions small, focused, and side-effect free where possible.
- Type conditional routers with `Literal[...]` so static type checkers catch invalid destinations early.
- Test reducers independently for `None`, empty collections, duplicates, and order preservation.
- Prefer `@pytest.mark.parametrize` to cover edge cases without duplicating test functions.
- Always run unit tests before slower integration or live-model evaluation suites in CI.

## 16. Comparison with Related Concepts

| Test Layer | Scope | Speed | Checkpointer Needed | External APIs |
| :--- | :--- | :--- | :--- | :--- |
| **Unit Testing** | Single node, router, reducer, `Command` | Milliseconds | No | None |
| **Integration Testing** | Full compiled `StateGraph`, threads, interrupts | Tens of ms | Yes (`InMemorySaver`) | Faked / Mocked |
| **Agent Testing** | Multi-step tool loops and trajectories | ms–seconds | Yes | Fake ChatModel |
| **Evaluation** | Quality, groundedness, helpfulness | Seconds–minutes | Optional | Usually live LLM |

## 17. Key Takeaways

- Treat nodes, routers, and reducers as first-class Python units worthy of direct, fast unit tests.
- Return partial state updates—never mutate incoming `state` in place.
- Combine direct unit assertions with a minimal compiled-graph smoke test to catch wiring mismatches immediately.
- Use `START`, `END`, and `Command` from `langgraph>=1.0.0` for clean, self-documenting contracts.

## 18. Interview Questions & Answers

1. **Q: Why shouldn't a LangGraph node mutate the input `state` dict in place during unit tests or production?**
   **A:** LangGraph applies channel reducers to the *returned partial patch*. Mutating a list in place can bypass reducer deduplication, corrupt historical snapshots, or double-append items when `operator.add` runs over the mutated reference. Returning a fresh delta dict keeps execution pure and replay-safe.
2. **Q: How do you test a conditional router without running an LLM or compiling the graph?**
   **A:** Pass minimal `TypedDict` state dicts representing each boundary condition directly into the router function and assert the returned node key matches the expected `Literal[...]` string.
3. **Q: What edge cases should every custom LangGraph reducer unit test cover?**
   **A:** `None` on either side, empty lists/dicts, duplicate items, ordering stability, non-mutation of inputs, and idempotence (re-applying an identical update when applicable).
4. **Q: How does `Command(update=..., goto=...)` simplify unit testing?**
   **A:** It bundles state updates and routing decisions into a single inspectable return object, letting one test assert both `.update` and `.goto` without needing a separate router function or full graph invocation.
5. **Q: What bug can unit tests miss that a minimal compiled-graph test catches?**
   **A:** Wiring defects such as misspelled node names, missing edges from `START` to a node, conditional edge map mismatches, or forgetting to attach a reducer via `Annotated[list[str], operator.add]`.

## 19. Official Documentation & References

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangChain Academy](https://academy.langchain.com/)

# Notes — Integration Testing

> Module: **14 — Testing & Observability** | Lesson: **02 — Integration Testing**

## 1. Introduction

Unit tests prove each piece of a LangGraph workflow works alone, but real bugs frequently hide in the **seams**: an edge pointing to the wrong node, a reducer overwriting instead of appending across turns, two users sharing a leaked checkpoint, or a human-in-the-loop `interrupt` failing to resume cleanly. **Integration testing** exercises the compiled `StateGraph` end-to-end with `InMemorySaver` and real super-step execution.

## 2. What Is the Concept

Integration testing compiles the full `StateGraph` with an isolated checkpointer (`InMemorySaver`), invokes it across one or more turns using `RunnableConfig` (`configurable.thread_id`), inspects intermediate snapshots (`get_state`), and validates `interrupt()` / `Command(resume=...)` pause-and-resume lifecycles—all offline using fake models/tools where needed.

## 3. Why It Is Important

- **Validates topology & reducers together:** Confirms edges, conditional routes, `Command.goto`, and `Annotated` reducers behave properly across multi-step super-steps.
- **Verifies persistence semantics:** Proves state survives across turns inside a single `thread_id` and never leaks across different `thread_id` values.
- **Protects human-in-the-loop UX:** Ensures approval/rejection branches resume cleanly from the exact paused node without repeating completed side effects.
- **Replaces brittle manual QA:** Running a full interrupt/resume matrix in `pytest` takes milliseconds instead of manual clicking in a UI.

## 4. Core Concepts & Terminology

- **Compiled graph (`CompiledStateGraph`):** Result of `builder.compile(checkpointer=...)`.
- **`InMemorySaver`:** Canonical `langgraph>=1.0.0` in-memory checkpointer ideal for isolated test suites (replaces legacy `MemorySaver` alias).
- **`thread_id`:** Session identifier passed via `config={"configurable": {"thread_id": "..."}}` that scopes checkpoints.
- **Super-step:** One synchronous execution wave where all scheduled nodes run, return deltas, and commit a new checkpoint.
- **`interrupt(payload)`:** Pauses execution inside a node, persists state, and exposes `__interrupt__` in the returned result.
- **`Command(resume=value)`:** Resumes a paused thread, returning `value` as the result of the `interrupt()` call inside the paused node.
- **`StateSnapshot`:** Returned by `graph.get_state(config)` with `.values`, `.next`, `.config`, and `.metadata`.

## 5. How It Works Internally

When a node calls `interrupt(payload)`:
1. LangGraph raises an internal interrupt signal caught by the Pregel runtime.
2. The checkpointer commits state up to the start of the interrupted node, recording the pending interrupt payload and setting `snapshot.next` to the paused node name.
3. `invoke()` returns a dict containing `"__interrupt__": [Interrupt(value=payload, ...)]`.
4. Calling `invoke(Command(resume=decision), config=same_config)` re-enters that node from the top and supplies `decision` as the return value of `interrupt(...)`, then finishes the remaining graph edges.

Crucial consequence: **any code *before* `interrupt()` inside the same node runs again on resume!** Integration tests verify that pre-interrupt code is idempotent or moved to an upstream node.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S["Start: invoke(input, thread_id)"] --> SUB["submit node"]
    SUB --> GATE{"policy_gate(amount)"}
    GATE -- "amount <= 100" --> AUTO["auto_approve"]
    GATE -- "amount > 100" --> INT["manager_approval: interrupt(payload)"]
    INT --> PAUSE["Checkpoint saved; next = manager_approval"]
    PAUSE --> RES["invoke(Command(resume=decision), thread_id)"]
    RES --> FIN["finalize node"]
    AUTO --> FIN
    FIN --> ENDNODE["END: Assert final state and history"]
```

## 7. Important APIs / Classes / Methods / Parameters

| API / Class | Module | Role in Integration Testing |
| :--- | :--- | :--- |
| `InMemorySaver()` | `langgraph.checkpoint.memory` | Fresh isolated checkpointer per test fixture. |
| `builder.compile(checkpointer=saver)` | `langgraph.graph` | Enables persistence, `get_state`, and `interrupt` support. |
| `interrupt(value)` | `langgraph.types` | Pauses graph and surfaces review payload to caller. |
| `Command(resume=value)` | `langgraph.types` | Resumes interrupted thread with caller's decision. |
| `graph.get_state(config)` | `CompiledStateGraph` | Inspects current `.values` and pending `.next` tuple. |
| `pytest-asyncio` | `pytest_asyncio` | Runs `await graph.ainvoke(...)` / `astream(...)` integration tests. |

## 8. Syntax & Code Explanations

```python
saver = InMemorySaver()
graph = build_expense_graph(checkpointer=saver)
config = {"configurable": {"thread_id": "exp-mgr-approve"}}

paused = graph.invoke({"employee": "bob", "amount": 250.0}, config=config)
assert "__interrupt__" in paused
assert graph.get_state(config).next == ("manager_approval",)

resumed = graph.invoke(
    Command(resume={"approved": True, "note": "within Q4 budget"}),
    config=config,
)
assert resumed["approved"] is True
```

Notice that passing `config` with the **exact same `thread_id`** is required for `Command(resume=...)` to locate the paused checkpoint.

## 9. Step-by-Step Implementation

1. **Create a graph-builder fixture:** Write a `pytest` fixture that instantiates a brand-new `InMemorySaver()` and returns `builder.compile(checkpointer=saver)`.
2. **Test the un-interrupted happy path:** Invoke with a unique `thread_id`, verify final state and reducer history, and confirm `"__interrupt__"` is absent.
3. **Test pause & snapshot inspection:** Invoke a payload that triggers `interrupt()`, assert `__interrupt__[0].value`, and assert `graph.get_state(config).next`.
4. **Test all resume branches:** Resume separate threads with approval and rejection payloads and verify distinct terminal states.
5. **Test thread isolation:** Execute two distinct `thread_id` values against the *same* `InMemorySaver` and assert zero cross-thread leakage.
6. **Add async coverage if nodes are async:** Mirror critical paths using `@pytest.mark.asyncio` and `await graph.ainvoke(...)`.

## 10. Practical Examples

See the complete runnable offline script at [code/01_integration_testing.py](./code/01_integration_testing.py). It covers:
- `test_auto_approve_end_to_end`: verifies direct completion without interrupt.
- `test_interrupt_and_resume_approved_and_rejected`: checks `__interrupt__` payload, `get_state(config).next`, and both resume outcomes.
- `test_thread_isolation_with_shared_checkpointer`: proves two threads sharing one `InMemorySaver` remain isolated.

```bash
pytest 14-testing-and-observability/02-integration-testing/code/01_integration_testing.py
```

## 11. Expected Output

*Illustrative Output (when executed in an environment with `langgraph>=1.0.0` installed):*

```text
PASS: test_auto_approve_end_to_end
PASS: test_interrupt_and_resume_approved_and_rejected
PASS: test_thread_isolation_with_shared_checkpointer
All 3 integration tests passed.
```

## 12. Real-World Applications

- **Expense & procurement approvals:** Guarantee policy thresholds pause correctly and record reviewer notes verbatim.
- **Multi-turn customer support bots:** Verify conversation memory persists across turns without leaking between customers.
- **Migration safety:** Run the same integration suite against `InMemorySaver` locally and a PostgreSQL checkpointer in staging.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Catches topology, reducer, and checkpointer bugs together | Slightly slower than pure unit tests |
| Tests true `interrupt` / `Command(resume=...)` mechanics | `InMemorySaver` does not catch DB serialization/pickle issues (test real checkpointer in staging) |
| Zero external infra required locally | Needs disciplined unique `thread_id` generation or fresh savers per test |

## 14. Common Mistakes & Troubleshooting

- **Sharing a module-level `InMemorySaver` with a hard-coded `thread_id`:** Tests pollute each other and pass/fail depending on execution order. Always create a fresh `InMemorySaver()` per test or use `uuid.uuid4()`.
- **Non-idempotent side effects before `interrupt()`:** Because the interrupted node re-executes from line 1 on resume, placing `charge_card()` above `interrupt()` executes twice! Move side effects into a preceding or succeeding node.
- **Missing `configurable.thread_id`:** Invoking a checkpointed graph without `thread_id` raises a `ValueError`. Always pass `config={"configurable": {"thread_id": ...}}`.
- **Using legacy `MemorySaver`:** Prefer `from langgraph.checkpoint.memory import InMemorySaver` on `langgraph>=1.0.0`.

## 15. Best Practices

- Parameterize graph builders with `checkpointer=None` so tests can inject fresh `InMemorySaver` instances while production injects Postgres/SQLite savers.
- Assert *both* final state values and intermediate `history` / audit logs to detect duplicated node executions on resume.
- Verify rejection and invalid-resume payloads alongside the approval happy path.
- Periodically run a small smoke subset against your real database checkpointer to catch JSON/msgpack serialization errors.

## 16. Comparison with Related Concepts

| Aspect | Unit Testing | Integration Testing | End-to-End Staging Test |
| :--- | :--- | :--- | :--- |
| Graph compiled? | No (optional smoke) | Yes | Yes |
| Checkpointer | None | `InMemorySaver` | Postgres / Persistent DB |
| External LLM/APIs | None | Faked / Mocked | Real or sandboxed |
| Primary Goal | Verify pure node logic | Verify topology, state & HITL lifecycle | Verify infra, auth & serialization |

## 17. Key Takeaways

- Always compile graphs with an isolated `InMemorySaver` per test.
- Test multi-thread isolation explicitly on a *shared* checkpointer instance.
- Verify both the paused `StateSnapshot` (`__interrupt__`, `.next`) and every `Command(resume=...)` outcome.
- Keep pre-interrupt code strictly idempotent because interrupted nodes re-run from the top on resume.

## 18. Interview Questions & Answers

1. **Q: Why does LangGraph re-execute code before `interrupt()` when you resume with `Command(resume=...)`?**
   **A:** LangGraph checkpoints state at the *node boundary*, not the Python instruction pointer. On resume, it restarts the interrupted node and substitutes the resume payload as the return value of `interrupt()`, making pre-interrupt idempotence critical.
2. **Q: How do you test that two concurrent user sessions never leak state?**
   **A:** Instantiate a single shared `InMemorySaver`, compile the graph with it, invoke two distinct `thread_id` configs with different inputs, and assert each `get_state(cfg).values` contains only its own data.
3. **Q: What is the difference between `InMemorySaver` and a production checkpointer during testing?**
   **A:** `InMemorySaver` skips durable storage I/O and is ideal for fast CI suites, whereas a real checkpointer (e.g., Postgres) validates schema migrations, concurrency locks, and wire serialization of custom objects.
4. **Q: How do you confirm a graph is paused rather than completed?**
   **A:** Check that `"__interrupt__"` is present in the `invoke()` return dict and verify `graph.get_state(config).next` is non-empty (pointing to the interrupted node tuple).
5. **Q: Why shouldn't integration tests reuse the same `thread_id` across tests?**
   **A:** Reusing a `thread_id` on a shared saver carries leftover messages and reducer history into later tests, producing flaky order-dependent failures.

## 19. Official Documentation & References

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangGraph Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

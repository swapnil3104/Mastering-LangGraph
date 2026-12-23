# Common LangGraph Errors & Fixes

Diagnostic table and troubleshooting patterns for the most frequent LangGraph runtime, compilation, persistence, and streaming errors.

---

## 1. Quick Diagnostic Matrix

| Error / Symptom | Root Cause | Fix |
| :--- | :--- | :--- |
| `InvalidUpdateError: At key 'x': Can receive only one value per step` | Two or more parallel nodes updated the same unannotated (overwrite) state key in the same super-step | Attach a reducer (`Annotated[list[str], operator.add]` or custom merge fn), or write to distinct keys per branch |
| `GraphRecursionError: Recursion limit of 25 reached` | Cyclic edge or agent loop never reached `END` within `recursion_limit` | Add an explicit iteration counter + exit branch, verify routing logic, and only raise `config={"recursion_limit": N}` when legitimate |
| `ValueError: Checkpointer requires one or more of the following 'configurable' keys: thread_id` | Graph compiled with a checkpointer was invoked without a `thread_id` | Pass `config={"configurable": {"thread_id": "unique-id"}}` on every call |
| `ValueError: interrupt() requires a checkpointer` / interrupt never pauses | Graph was compiled without a checkpointer (or invoked without `thread_id`) | Compile with `checkpointer=InMemorySaver()` (or SQLite/Postgres) and supply `thread_id` |
| Interrupt restarts from beginning instead of resuming | Caller invoked `.invoke(initial_input, config)` instead of `Command(resume=...)` | Resume with `app.invoke(Command(resume=value), config=config)` on the exact same `thread_id` |
| Duplicate side effects after `interrupt()` | Side-effecting code (email, API charge, DB write) ran *before* `interrupt()` in the same node, which re-executes on resume | Place `interrupt()` in its own gate node or *before* any side effect, and keep side effects idempotent |
| `Expected dict, got <type>` | Node returned a string, list, `None` (no explicit return), or wrong object type | Return a partial `dict` update (e.g. `{"key": val}`), `{}` for a no-op, or a `Command(...)` |
| `KeyError: 'foo'` inside a node | Node read `state["foo"]` before any node or caller initialized it | Initialize optional keys in caller input, mark `NotRequired[T]`, or use `state.get("foo", default)` |
| `ValueError: Found edge starting at unknown node` / unreachable node | Typo in node name passed to `add_edge()` / `add_conditional_edges()`, or node never connected from `START` | Match exact node name string; inspect topology via `app.get_graph().draw_mermaid()` |
| `ImportError: grandalf` | Calling `.draw_ascii()` without optional `grandalf` installed | Run `pip install grandalf` or `uv add grandalf`, or use `.draw_mermaid()` |
| `ImportError: cannot import name 'create_react_agent'` or deprecation warning | Using removed/deprecated v0.x import path | Switch to `from langchain.agents import create_agent` (`langchain >= 1.0.0`) |
| `TypeError: Object of type ... is not JSON serializable` | Non-serializable object (client, socket, custom class) stored in state with checkpointer | Move clients/connections into `context_schema` (`Runtime[Context]`), keep state pure data |
| State disappears across process restarts | Using `InMemorySaver` or `InMemoryStore` in production | Switch to `SqliteSaver` (single-node local) or `PostgresSaver` / `PostgresStore` (multi-worker prod) |
| Unexpected duplicate messages or broken tool calls | Appending raw dicts with `operator.add` instead of `add_messages`, or trimming an `AIMessage(tool_calls=...)` without its matching `ToolMessage` | Use `MessagesState` / `add_messages` and always trim message history on complete turn boundaries |
| Missing `Command` destination in Mermaid diagram | Node returns `Command(goto="target")` without static edges or `destinations` metadata | Annotate return type `Command[Literal["a", "b"]]` or pass `destinations=("a", "b")` to `add_node()` |
| Subgraph parent jump fails | Returning `Command(goto="parent_node")` from a subgraph without specifying `graph=Command.PARENT` | Pass `graph=Command.PARENT` so LangGraph routes in the parent graph's namespace |

---

## 2. Debugging Checklist

1. **Print the compiled topology:** `print(app.get_graph(xray=True).draw_mermaid())` — catches dead ends, typos, and missing fan-in edges immediately.
2. **Stream with `"updates"` or `"debug"` mode:** Identify the exact super-step and node where state drifted or looped.
3. **Inspect checkpoint state:** `snap = app.get_state(config)` shows `snap.values`, `snap.next`, and `snap.tasks` (including pending interrupts and errors).
4. **Trace with LangSmith:** Set `LANGSMITH_TRACING=true` and inspect token counts, latency, tool arguments, and nested subgraph spans.
5. **Reproduce with a deterministic unit test:** Isolate the failing node or routing function with an offline mock LLM and assert exact state deltas.

---

## 3. Official References

- [Graph API Troubleshooting & Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Interrupts Rules & Re-execution Behavior](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph v1 Migration Guide](https://docs.langchain.com/oss/python/releases/langgraph-v1)

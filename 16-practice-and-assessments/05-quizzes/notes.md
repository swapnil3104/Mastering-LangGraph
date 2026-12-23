# Notes — LangGraph Mastery Quizzes

> **Module:** `16 — Practice & Assessments` | **Lesson:** `05 — Quizzes`  
> **Target Version:** `langgraph >= 1.0.0`, `langchain >= 1.0.0`

Use these 15 scenario-driven questions to check comprehension across the entire curriculum. Try answering before opening the `<details>` answer key below each block.

---

## Section A: Core Architecture & State Management

**Q1.** What happens when two parallel nodes return updates to the same `TypedDict` key that has **no** reducer annotation?
- A) The second node alphabetically wins silently.
- B) LangGraph merges them into a list automatically.
- C) LangGraph raises `InvalidUpdateError`.
- D) The graph falls back to sequential execution.

**Q2.** Which `add_messages` behavior occurs when a returned message has the **same `id`** as an existing message in state?
- A) It appends a duplicate copy at the end.
- B) It replaces (upserts) the existing message in place.
- C) It deletes both messages.
- D) It raises a duplicate-ID error.

**Q3.** Which parameter on `StateGraph(...)` replaces the deprecated `config_schema` parameter in LangGraph v1.0?
- A) `runtime_schema`
- B) `context_schema`
- C) `env_schema`
- D) `settings_schema`

**Q4.** Which schema option provides strict **runtime** field validation and coercion at graph boundaries?
- A) `TypedDict`
- B) `dataclasses.dataclass`
- C) Pydantic `BaseModel`
- D) Plain `dict`

**Q5.** What is the default `recursion_limit` in LangGraph when no custom config is passed?
- A) 10
- B) 25
- C) 50
- D) Unlimited

---

## Section B: Control Flow, Subgraphs & Agents

**Q6.** Which primitive spawns a variable number of parallel worker executions with distinct per-worker payloads?
- A) `Command`
- B) `Send`
- C) `RetryPolicy`
- D) `RemoveMessage`

**Q7.** From inside a compiled subgraph node, how do you jump directly to a node named `"escalate"` in the **parent** graph?
- A) `return Command(goto="escalate")`
- B) `return Command(goto="escalate", graph=Command.PARENT)`
- C) `return Send("escalate", state)`
- D) Raise a `ParentRouteException("escalate")`

**Q8.** Which import is the **current** v1.0 high-level agent factory replacing `langgraph.prebuilt.create_react_agent`?
- A) `from langgraph.agents import build_agent`
- B) `from langchain.agents import create_agent`
- C) `from langchain_core.agents import react_agent`
- D) `from langgraph.graph import AgentGraph`

**Q9.** Which `stream_mode` emits `{node_name: partial_update}` after each node finishes?
- A) `"values"`
- B) `"updates"`
- C) `"messages"`
- D) `"debug"`

**Q10.** When passing a list of source nodes `builder.add_edge(["a", "b"], "join")`, what topology is created?
- A) A sequential chain `a -> b -> join`.
- B) A fan-in join waiting for both `a` and `b` before invoking `join`.
- C) A conditional race invoking `join` when the faster node finishes.
- D) A cycle between `a` and `b`.

---

## Section C: Persistence, HITL & Production

**Q11.** What is the primary difference between a **Checkpointer** and a **Store**?
- A) Checkpointers persist thread-scoped run snapshots; Stores persist cross-thread long-term memory.
- B) Stores only work in memory; Checkpointers require Postgres.
- C) Checkpointers are for RAG embeddings; Stores are for tool schemas.
- D) They are identical aliases.

**Q12.** How must a caller resume a graph paused at `interrupt(payload)`?
- A) Call `app.invoke(initial_state, config=config)` again.
- B) Call `app.resume(value, thread_id=...)`.
- C) Call `app.invoke(Command(resume=value), config=config)` with the same `thread_id`.
- D) Mutate the checkpoint database directly.

**Q13.** Why is calling `send_email()` right **before** `interrupt()` inside the same node dangerous?
- A) `interrupt()` blocks SMTP ports.
- B) The node re-executes from line 1 when resumed, sending the email a second time.
- C) `send_email()` corrupts `add_messages`.
- D) LangGraph strips all imports inside interrupted nodes.

**Q14.** What does `app.update_state(old_snapshot.config, {"draft": "v2"})` do to checkpoint history?
- A) Permanently overwrites and deletes the old checkpoint.
- B) Appends a new checkpoint branching from `old_snapshot` while preserving history.
- C) Only modifies local RAM without touching the checkpointer.
- D) Clears the entire thread.

**Q15.** Which persistence backend is appropriate for a multi-worker production API server?
- A) `InMemorySaver`
- B) A global Python dictionary
- C) `PostgresSaver` / `PostgresStore`
- D) Local CSV files

---

## Answer Key & Explanations

| Q | Answer | Explanation |
| :-: | :-: | :--- |
| 1 | **C** | Default channels use last-write-wins (`LastValue`), which rejects multiple writes per super-step with `InvalidUpdateError`. |
| 2 | **B** | `add_messages` performs ID-based upsert (and supports deletion via `RemoveMessage`). |
| 3 | **B** | `context_schema` replaces deprecated `config_schema` and pairs with `Runtime[Context]`. |
| 4 | **C** | Pydantic `BaseModel` enforces runtime validation/coercion; `TypedDict` and `dataclass` do not validate at runtime. |
| 5 | **B** | Default `recursion_limit` is `25` super-steps per run. |
| 6 | **B** | `Send(node, payload)` dynamically spawns parallel workers with custom payloads (map-reduce). |
| 7 | **B** | `graph=Command.PARENT` routes the transition in the parent graph's namespace. |
| 8 | **B** | `from langchain.agents import create_agent` is the unified v1.0 agent API. |
| 9 | **B** | `"updates"` yields per-node deltas; `"values"` yields full state snapshots after each super-step. |
| 10 | **B** | Passing a list of source nodes registers a fan-in join edge awaiting all listed predecessors. |
| 11 | **A** | Checkpointers store per-thread execution snapshots; Stores manage cross-thread namespaces/facts. |
| 12 | **C** | Resuming requires `Command(resume=value)` with the same `configurable.thread_id`. |
| 13 | **B** | On resume, the node replays from its top line—always place side effects *after* `interrupt()` or in a separate node. |
| 14 | **B** | Checkpoints are immutable, enabling safe A/B time-travel branching. |
| 15 | **C** | `PostgresSaver` and `PostgresStore` support durable, concurrent multi-worker production workloads. |

## Scoring Guide

- **13–15:** Ready for production architecture & senior interviews.
- **9–12:** Solid grasp—revisit missed topics in the corresponding module `notes.md`.
- **0–8:** Re-read Modules `01`–`09` and run the offline drills in `01-beginner-exercises` and `02-intermediate-exercises`.

## Official References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)

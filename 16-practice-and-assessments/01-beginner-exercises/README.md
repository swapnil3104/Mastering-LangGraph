# 01 — Beginner Exercises

Build core muscle memory with `StateGraph`, `TypedDict` state schemas, pure node functions, `START`/`END` sentinels, static and conditional edges, and built-in list reducers—all without requiring any LLM API key.

## Learning Objectives

- Define clean `TypedDict` state schemas with overwrite and reducer-backed keys.
- Write pure nodes returning partial `dict` updates.
- Wire sequential, branching, and bounded cyclic topologies using `START`, `END`, and `add_conditional_edges`.
- Validate outputs using simple `assert` checks.

## Prerequisites

- [00 — Foundations](../../00-foundations/README.md)
- [01 — LangGraph Fundamentals](../../01-langgraph-fundamentals/README.md)
- [02 — State Management](../../02-state-management/README.md)
- [03 — Graph Construction](../../03-graph-construction/README.md)

## Concepts Covered

- `StateGraph`, `START`, `END`, and `.compile()`
- Partial state updates vs accidental mutation
- `operator.add` reducer for event logs
- Conditional routing with `Literal[...]` return annotations
- `app.get_graph().draw_mermaid()` sanity checks

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive study guide, problem-solving framework, and walkthroughs |
| [code/01_beginner_solutions.py](./code/01_beginner_solutions.py) | Runnable offline reference implementations for beginner exercises |
| [references.md](./references.md) | Official LangGraph documentation and API version notes |

## Practical Learning Sequence

1. Read the strategy and common-mistakes sections in [notes.md](./notes.md).
2. Attempt each prompt in `exercises/` *(omitted in current layout)* before inspecting the code.
3. Run and compare with [code/01_beginner_solutions.py](./code/01_beginner_solutions.py).
4. Print the Mermaid diagram of your graph and verify there are no dead ends.

## Run the Example

```bash
python 16-practice-and-assessments/01-beginner-exercises/code/01_beginner_solutions.py
```

## Expected Outcomes

- Build and test a 3-node sequential pipeline from memory in under 10 minutes.
- Avoid `KeyError`, non-dict node returns, and missing `END` transitions.

## Official Documentation

- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)

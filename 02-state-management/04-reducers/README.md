# 04 — Reducers

Attach reducer functions with `typing.Annotated` to accumulate lists, merge dicts, deduplicate collections, or apply custom conflict-resolution rules safely across super-steps and parallel branches.

## Topic Overview

Default `LastValue` channels forbid two nodes from writing to the same key in one super-step. **Reducers** solve this cleanly by declaring *how* multiple updates should be combined—whether by concatenating logs (`operator.add`), keeping the maximum score (`max`), deduplicating tags (`merge_unique`), or merging dictionaries with tombstone deletion.

## Learning Objectives

By the end of this lesson, you will be able to:

- Attach built-in and custom reducers to state fields using `typing.Annotated[Type, reducer_fn]`.
- Explain how `BinaryOperatorAggregate` folds sequential and parallel writes.
- Design pure, deterministic, non-mutating reducers (avoiding in-place `.append()` / `.update()` bugs).
- Recognize when commutativity and associativity matter for parallel fan-out/fan-in workflows.

## Prerequisites

- [03 — State Updates](../03-state-updates/README.md) (especially `LastValue` vs parallel write conflicts).
- Basic familiarity with `typing.Annotated` and Python's `operator` module.

## Concepts Covered

- `Annotated[FieldType, reducer_fn]` syntax
- `BinaryOperatorAggregate` internal folding loop
- Built-in `operator.add` reducer for list accumulation & fan-in
- Custom pure reducers (`merge_unique`, `keep_max`, dict merge with deletion)
- Commutativity, associativity, and idempotency properties
- Avoiding in-place mutation of `existing`

## Lesson Contents

| File | Description |
| :--- | :--- |
| [README.md](./README.md) | Lesson overview, objectives, run commands, and navigation |
| [notes.md](./notes.md) | Comprehensive 19-section guide to built-in & custom reducers |
| [code/01_add_reducer.py](./code/01_add_reducer.py) | Parallel audit fan-out/fan-in accumulating logs with `operator.add` |
| [code/02_custom_reducer.py](./code/02_custom_reducer.py) | Hybrid search combining `merge_unique` and `keep_max` reducers |
| [references.md](./references.md) | Curated official docs and current (`>=1.0.0`) vs deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) paying close attention to purity and commutativity rules.
2. Run [code/01_add_reducer.py](./code/01_add_reducer.py) to observe parallel `operator.add` accumulation.
3. Run [code/02_custom_reducer.py](./code/02_custom_reducer.py) to examine custom deduplication and max-score merging.
5. Move to [05 — MessagesState](../05-messages-state/README.md) to explore LangGraph's specialized `add_messages` reducer.

## Running the Code

```bash
python 02-state-management/04-reducers/code/01_add_reducer.py
python 02-state-management/04-reducers/code/02_custom_reducer.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Modify `02_custom_reducer.py` to start `best_score` at `0.95` and verify lower incoming scores never overwrite it.
- **Intermediate:** Write a pure `merge_dicts(existing, incoming)` reducer supporting key deletion when an incoming value is `None`.
- **Advanced:** Build a bounded sliding-window log reducer (`keep_last_n`) and a weighted-average/running-stats accumulator handling `None`/empty initial states safely.

**Outcome:** You will design bug-free, order-resilient reducers capable of merging arbitrary parallel agent outputs.

## Navigation

- **Previous Lesson:** [03 — State Updates](../03-state-updates/README.md)
- **Next Lesson:** [05 — MessagesState](../05-messages-state/README.md)

## Official Documentation

- [LangGraph Graph API — Reducers](https://docs.langchain.com/oss/python/langgraph/graph-api#reducers)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

# 03 — State Updates

Understand default overwrite (`LastValue`) semantics, why nodes should always return **partial dictionary updates**, and how single-writer key ownership prevents bugs during sequential and parallel execution.

## Topic Overview

In LangGraph, returning `{"grade": "A"}` does **not** wipe out the rest of your state—it updates *only* the `grade` channel and preserves every omitted key. Returning full copied dicts (`{**state, "grade": "A"}`) is a common anti-pattern that causes accidental overwrites in parallel branches and bloats streaming logs.

## Learning Objectives

By the end of this lesson, you will be able to:

- Predict exact state values after sequential overwrite updates on `LastValue` channels.
- Write clean partial updates that emit only the keys each node owns.
- Inspect node-by-node deltas using `app.stream(..., stream_mode="updates")`.
- Diagnose why two parallel nodes updating the same unannotated key trigger `InvalidUpdateError`.

## Prerequisites

- [01 — Understanding State](../01-understanding-state/README.md)
- [02 — State Schema](../02-state-schema/README.md)

## Concepts Covered

- Default overwrite semantics (`LastValue` channel)
- Partial updates vs full-state replacement anti-pattern
- Single-writer key ownership per super-step
- Inspecting deltas with `stream_mode="updates"` vs `stream_mode="values"`
- Returning `{}` for no-op / read-only nodes

## Lesson Contents

| File | Description |
| :--- | :--- |
| [README.md](./README.md) | Lesson overview, objectives, run commands, and navigation |
| [notes.md](./notes.md) | Comprehensive 19-section guide to state updates & overwrite mechanics |
| [code/01_state_update.py](./code/01_state_update.py) | Sequential `DraftState` overwrites across `write_v1` and `revise_v2` |
| [code/02_partial_state_update.py](./code/02_partial_state_update.py) | Minimal single-key ownership in `ReportState` |
| [references.md](./references.md) | Curated official docs and current (`>=1.0.0`) vs deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to internalize `LastValue` merge semantics.
2. Run [code/01_state_update.py](./code/01_state_update.py) to observe sequential overwrites.
3. Run [code/02_partial_state_update.py](./code/02_partial_state_update.py) to see clean partial key ownership.
5. Proceed to [04 — Reducers](../04-reducers/README.md) to handle intentional parallel writes to the same key.

## Running the Code

```bash
python 02-state-management/03-state-updates/code/01_state_update.py
python 02-state-management/03-state-updates/code/02_partial_state_update.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Stream `02_partial_state_update.py` with `stream_mode="updates"` to verify exact emitted keys.
- **Intermediate:** Add a parallel `generate_feedback` node running alongside `evaluate_approval` on a distinct owned key.
- **Advanced:** Deliberately reproduce `InvalidUpdateError` by having two parallel nodes write to the same unannotated key, then refactor using key ownership (and preview reducer-based resolution).

**Outcome:** You will write minimal, conflict-free node updates that scale cleanly to parallel graph topologies.

## Navigation

- **Previous Lesson:** [02 — State Schema](../02-state-schema/README.md)
- **Next Lesson:** [04 — Reducers](../04-reducers/README.md)

## Official Documentation

- [LangGraph Graph API — State Updates](https://docs.langchain.com/oss/python/langgraph/graph-api#state)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Streaming](https://docs.langchain.com/oss/python/langgraph/streaming)

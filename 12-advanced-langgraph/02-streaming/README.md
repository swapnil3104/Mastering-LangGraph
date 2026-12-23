# 02 — Streaming

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

Production AI applications cannot make users stare at a spinner until an entire multi-step graph finishes. LangGraph provides first-class **streaming** directly from the Pregel runtime across five built-in modes—`values`, `updates`, `messages`, `custom`, and `debug`—plus multi-mode multiplexing and subgraph namespacing.

## Learning Objectives

- Select the right `stream_mode` (`values`, `updates`, `messages`, `custom`, `debug`) for each UI or telemetry use case.
- Emit structured progress bars, status updates, and intermediate artifacts from inside nodes using `get_stream_writer()`.
- Multiplex multiple stream modes simultaneously and unpack `(mode, chunk)` tuples (and `(namespace, mode, chunk)` with `subgraphs=True`).
- Recognize the trade-offs between `stream()` and `astream()` and how LangGraph v2 stream envelopes work.

## Prerequisites

- Completion of [01 — Runtime and Execution](../01-runtime-and-execution/README.md).
- Familiarity with Python generators and dictionaries.

## Concepts Covered

- All 5 stream modes: `values`, `updates`, `messages`, `custom`, `debug`
- `get_stream_writer()` from `langgraph.config`
- Multi-mode streaming (`stream_mode=["updates", "custom"]`)
- Subgraph streaming (`subgraphs=True`) and namespace tuples
- Sync (`stream`) vs. async (`astream`) streaming patterns

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive streaming guide, architecture diagram, mode matrix, and interview Q&As |
| [code/01_streaming.py](./code/01_streaming.py) | Offline demo showcasing `values`, `updates`, `custom`, multi-mode, and `subgraphs=True` |
| [references.md](./references.md) | Official streaming documentation and current vs. deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to compare all five stream modes.
2. Run the offline example:
   ```bash
   python code/01_streaming.py
   ```
3. Review [references.md](./references.md).

## Exercises Overview & Expected Outcomes

- **Beginner:** Compare `stream_mode="values"` vs. `stream_mode="updates"` output shapes on a 3-node pipeline.
- **Intermediate:** Emit typed progress events (`pct`, `stage`, `message`) via `get_stream_writer()` while multiplexing `["updates", "custom"]`.
- **Advanced:** Stream nested subgraphs with `subgraphs=True` and route events cleanly using the namespace tuple.

## Official Documentation

- [Streaming Guide](https://docs.langchain.com/oss/python/langgraph/streaming)
- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

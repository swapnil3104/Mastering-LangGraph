"""Offline demonstration of LangGraph streaming modes and custom writers.

Covers:
1. Comparing stream_mode="values" vs. stream_mode="updates".
2. Emitting immediate ephemeral progress events via get_stream_writer().
3. Multiplexing multiple stream modes: stream_mode=["updates", "custom"].
4. Namespaced subgraph streaming with subgraphs=True.

Requires langgraph>=1.0.0. No API keys or network access required.
"""

from __future__ import annotations

from typing import TypedDict

from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph


class PipelineState(TypedDict):
    """State for the batch transform pipeline."""

    items: list[str]
    processed: list[str]
    summary: str


def transform_node(state: PipelineState) -> dict[str, list[str]]:
    """Transform each item and stream immediate custom progress events."""
    writer = get_stream_writer()
    items = state["items"]
    processed: list[str] = []
    for idx, item in enumerate(items, start=1):
        processed.append(item.upper())
        # Emitted immediately inside the node without polluting state/checkpoints.
        writer({"stage": "transform", "done": idx, "total": len(items)})
    return {"processed": processed}


def summarize_node(state: PipelineState) -> dict[str, str]:
    """Produce a concise summary of transformed items."""
    return {"summary": f"Processed {len(state['processed'])} items"}


def build_pipeline_graph():
    """Compile the two-node pipeline graph."""
    builder = StateGraph(PipelineState)
    builder.add_node("transform", transform_node)
    builder.add_node("summarize", summarize_node)
    builder.add_edge(START, "transform")
    builder.add_edge("transform", "summarize")
    builder.add_edge("summarize", END)
    return builder.compile()


class SubState(TypedDict):
    """State shared by the simple subgraph example."""

    topic: str
    result: str


def sub_worker(state: SubState) -> dict[str, str]:
    """Emit custom events from inside a nested subgraph."""
    writer = get_stream_writer()
    writer({"sub_event": "started", "topic": state["topic"]})
    writer({"sub_event": "finished", "topic": state["topic"]})
    return {"result": f"analyzed:{state['topic']}"}


def build_parent_with_subgraph():
    """Compile a parent graph containing a nested compiled subgraph node."""
    sub_builder = StateGraph(SubState)
    sub_builder.add_node("worker", sub_worker)
    sub_builder.add_edge(START, "worker")
    sub_builder.add_edge("worker", END)
    sub_graph = sub_builder.compile()

    parent_builder = StateGraph(SubState)
    parent_builder.add_node("analysis_sub", sub_graph)
    parent_builder.add_edge(START, "analysis_sub")
    parent_builder.add_edge("analysis_sub", END)
    return parent_builder.compile()


def main() -> None:
    """Execute and verify all streaming modes offline."""
    pipeline = build_pipeline_graph()
    payload: PipelineState = {
        "items": ["alpha", "beta", "gamma"],
        "processed": [],
        "summary": "",
    }

    print("=== 1. stream_mode='values' ===")
    values_chunks = list(pipeline.stream(payload, stream_mode="values"))
    for i, snap in enumerate(values_chunks):
        print(f"  step {i}: {snap}")
    assert len(values_chunks) == 3  # initial, after transform, after summarize
    assert values_chunks[-1]["summary"] == "Processed 3 items"

    print("\n=== 2. stream_mode=['updates', 'custom'] ===")
    events: list[tuple[str, object]] = []
    for mode, chunk in pipeline.stream(payload, stream_mode=["updates", "custom"]):
        events.append((mode, chunk))
        print(f"  [{mode:<7}] {chunk}")

    custom_events = [c for m, c in events if m == "custom"]
    update_events = [c for m, c in events if m == "updates"]
    assert len(custom_events) == 3
    assert len(update_events) == 2
    # Custom progress events MUST arrive before transform's updates delta.
    first_update_idx = next(i for i, (m, _) in enumerate(events) if m == "updates")
    assert all(m == "custom" for m, _ in events[:first_update_idx])

    # Confirm get_stream_writer() is a safe no-op during non-streaming invoke().
    invoked = pipeline.invoke(payload)
    assert invoked["processed"] == ["ALPHA", "BETA", "GAMMA"]

    print("\n=== 3. Subgraph Streaming (subgraphs=True) ===")
    parent = build_parent_with_subgraph()
    root_updates = 0
    sub_custom = 0
    for namespace, mode, chunk in parent.stream(
        {"topic": "streaming", "result": ""},
        stream_mode=["updates", "custom"],
        subgraphs=True,
    ):
        if namespace == () and mode == "updates":
            root_updates += 1
        elif len(namespace) > 0 and mode == "custom":
            sub_custom += 1
            assert namespace[0].startswith("analysis_sub:")
        print(f"  ns={namespace} | mode={mode} | chunk={chunk}")

    print(f"Root updates: {root_updates} | Subgraph custom events: {sub_custom}")
    assert root_updates >= 1
    assert sub_custom == 2
    print("\nAll streaming assertions passed.")


if __name__ == "__main__":
    main()

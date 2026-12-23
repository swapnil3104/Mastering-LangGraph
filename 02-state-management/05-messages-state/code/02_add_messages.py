"""Demonstrating add_messages behavior: append, update-by-id, and RemoveMessage.

`add_messages` is a specialized message reducer that supersedes plain
`operator.add` for chat history by:
  1. Coercing message-like tuples/dicts into LangChain BaseMessage objects.
  2. Assigning unique IDs when missing.
  3. Replacing existing messages in place when IDs match (upsert).
  4. Deleting messages when passed `RemoveMessage(id=...)`.
"""

from __future__ import annotations

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, RemoveMessage

from langgraph.graph.message import add_messages


def demonstrate_add_messages() -> None:
    """Run append, update-by-id, and deletion examples with add_messages."""
    existing: list[AnyMessage] = [
        HumanMessage(id="m1", content="What is LangGraph?"),
        AIMessage(id="m2", content="Draft answer..."),
    ]

    # 1. Update message with matching id (`m2`) and append a new message (`m3`).
    updated = add_messages(
        existing,
        [
            AIMessage(
                id="m2",
                content="LangGraph is a stateful graph orchestration framework.",
            ),
            HumanMessage(id="m3", content="Thanks!"),
        ],
    )
    print("=== After update + append ===")
    for msg in updated:
        print(f"[{msg.id}] {msg.type}: {msg.content}")

    # 2. Remove message `m1` using RemoveMessage (id must match an existing message).
    trimmed = add_messages(updated, [RemoveMessage(id="m1")])
    print("\n=== After RemoveMessage(id='m1') ===")
    for msg in trimmed:
        print(f"[{msg.id}] {msg.type}: {msg.content}")


if __name__ == "__main__":
    demonstrate_add_messages()

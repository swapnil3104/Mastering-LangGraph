"""06 — Message Handling (LangGraph >=1.0.0, LangChain >=1.0.0).

Demonstrates robust multi-turn message management in LangGraph:
  - `MessagesState` & `add_messages` (append, upsert-by-ID, delete)
  - Non-destructive `trim_messages(..., include_system=True, start_on="human")`
  - Destructive rolling summarization + `RemoveMessage(id=...)`
  - Clearing conversation history with `RemoveMessage(id=REMOVE_ALL_MESSAGES)`

Runs offline by default using a deterministic mock chat model.
To use a real provider instead:

    from langchain.chat_models import init_chat_model
    model = init_chat_model("openai:gpt-4o-mini", temperature=0.0)
    # Requires OPENAI_API_KEY in your environment.
"""

from __future__ import annotations

from typing import Any, Literal

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    RemoveMessage,
    SystemMessage,
    trim_messages,
)
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.message import REMOVE_ALL_MESSAGES, add_messages


def approx_token_counter(messages: list[BaseMessage]) -> int:
    """Fast deterministic token counter for offline trimming tests."""
    return sum(max(1, len(str(m.content)) // 4) + 4 for m in messages)


class MockConversationModel(BaseChatModel):
    """Offline mock model handling both chat replies and summarization."""

    @property
    def _llm_type(self) -> str:
        return "mock-conversation"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt_text = "\n".join(str(m.content) for m in messages)
        if "Summarize these earlier messages" in prompt_text:
            summary_lines = [
                f"- {type(m).__name__.replace('Message', '')}: {m.content}"
                for m in messages[1:]
                if not isinstance(m, SystemMessage)
            ]
            reply = "Summary: " + " | ".join(summary_lines[:3])
        else:
            last = str(messages[-1].content) if messages else ""
            reply = f"Acknowledged ({len(messages)} context msgs): {last}"
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=reply))])


class ConversationState(MessagesState):
    """Extends MessagesState with a rolling summary & compaction counter."""

    summary: str
    archived_count: int


def build_memory_graph(
    model: BaseChatModel,
    *,
    compact_threshold: int = 4,
    keep_recent: int = 2,
    max_prompt_tokens: int = 120,
):
    """Build a graph combining rolling summarization with non-destructive trimming."""

    def should_compact(state: ConversationState) -> Literal["summarize", "chat"]:
        return "summarize" if len(state["messages"]) > compact_threshold else "chat"

    def summarize_and_prune_node(state: ConversationState) -> dict[str, Any]:
        msgs = state["messages"]
        to_archive = msgs[:-keep_recent]
        prev_summary = state.get("summary", "")

        summary_prompt: list[BaseMessage] = [
            SystemMessage(content="Summarize these earlier messages concisely."),
            *([HumanMessage(content=f"Existing summary: {prev_summary}")] if prev_summary else []),
            *to_archive,
        ]
        summary_msg = model.invoke(summary_prompt)
        removals = [RemoveMessage(id=m.id) for m in to_archive if m.id]
        return {
            "summary": str(summary_msg.content),
            "archived_count": state.get("archived_count", 0) + len(removals),
            "messages": removals,
        }

    def chat_node(state: ConversationState) -> dict[str, Any]:
        system_content = "You are a helpful LangGraph assistant."
        if state.get("summary"):
            system_content += f"\nEarlier context: {state['summary']}"

        prompt_msgs = [SystemMessage(content=system_content), *state["messages"]]
        # Non-destructive trim ensures we never exceed the model context budget
        # or split tool-call pairs awkwardly.
        safe_window = trim_messages(
            prompt_msgs,
            max_tokens=max_prompt_tokens,
            token_counter=approx_token_counter,
            strategy="last",
            include_system=True,
            start_on="human",
        )
        response = model.invoke(safe_window)
        return {"messages": [response]}

    builder = StateGraph(ConversationState)
    builder.add_node("summarize", summarize_and_prune_node)
    builder.add_node("chat", chat_node)
    builder.add_conditional_edges(
        START,
        should_compact,
        {"summarize": "summarize", "chat": "chat"},
    )
    builder.add_edge("summarize", "chat")
    builder.add_edge("chat", END)
    return builder.compile()


def main() -> None:
    """Verify upsert, trim_messages, rolling compaction, and full reset."""
    # 1. Verify add_messages upsert-by-ID semantics directly
    base = [
        HumanMessage(id="m1", content="Hello"),
        AIMessage(id="m2", content="Draft typo"),
    ]
    merged = add_messages(base, [AIMessage(id="m2", content="Corrected reply")])
    assert len(merged) == 2
    assert merged[1].content == "Corrected reply"

    # 2. Verify REMOVE_ALL_MESSAGES resets cleanly (empty list would be a no-op)
    unchanged = add_messages(merged, [])
    assert len(unchanged) == 2
    cleared = add_messages(merged, [RemoveMessage(id=REMOVE_ALL_MESSAGES)])
    assert cleared == []

    # 3. Verify rolling summarization + RemoveMessage inside LangGraph
    app = build_memory_graph(MockConversationModel(), compact_threshold=4, keep_recent=2)
    long_history: list[BaseMessage] = [
        HumanMessage(id="h1", content="My name is Ada."),
        AIMessage(id="a1", content="Nice to meet you, Ada."),
        HumanMessage(id="h2", content="I am building a LangGraph agent."),
        AIMessage(id="a2", content="Awesome! What tools does it need?"),
        HumanMessage(id="h3", content="Just explain message trimming."),
    ]
    result = app.invoke(
        {
            "messages": long_history,
            "summary": "",
            "archived_count": 0,
        }
    )

    assert result["archived_count"] == 3
    assert "Ada" in result["summary"]
    # Kept 2 recent (a2, h3) + 1 new AIMessage = 3 messages total
    assert len(result["messages"]) == 3
    assert isinstance(result["messages"][-1], AIMessage)

    print("=== Message Handling Offline Demo ===")
    print("add_messages upsert       : passed (ID preserved, content replaced)")
    print("REMOVE_ALL_MESSAGES reset : passed (cleared cleanly)")
    print(f"Archived message count    : {result['archived_count']}")
    print(f"Summary                   : {result['summary']}")
    print(f"Remaining message count   : {len(result['messages'])}")
    print(f"Final AI reply            : {result['messages'][-1].content}")
    print("All assertions passed!")


if __name__ == "__main__":
    main()

"""02 — Chat Model Integration (LangGraph >=1.0.0, LangChain >=1.0.0).

Demonstrates clean, provider-agnostic chat model integration in LangGraph:
  - Dependency injection of `BaseChatModel` into `build_graph(model)`
  - Forwarding `RunnableConfig` inside graph nodes
  - `invoke()`, `batch()`, and `stream_mode="messages"` token streaming
  - Filtering streamed `AIMessageChunk` events by `metadata["langgraph_node"]`

Runs offline by default using a deterministic streaming mock chat model.
To use a real provider instead:

    from langchain.chat_models import init_chat_model
    model = init_chat_model("openai:gpt-4o-mini", temperature=0.0, timeout=30)
    app = build_integration_graph(model)
    # Requires OPENAI_API_KEY in your environment.
"""

from __future__ import annotations

from typing import Any, Iterator
from typing_extensions import TypedDict

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, MessagesState, StateGraph


class StreamingMockChatModel(BaseChatModel):
    """Offline mock model supporting both `_generate` and token `_stream`."""

    model_name: str = "mock-streaming-chat"

    @property
    def _llm_type(self) -> str:
        return "streaming-mock-chat"

    def _reply_text(self, messages: list[BaseMessage]) -> str:
        last_text = str(messages[-1].content) if messages else ""
        if "Classify intent:" in last_text:
            return "explanation" if "how" in last_text.lower() or "why" in last_text.lower() else "task"
        return "init_chat_model() lets every LangGraph node stay provider-agnostic."

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        text = self._reply_text(messages)
        ai_msg = AIMessage(
            content=text,
            usage_metadata={
                "input_tokens": max(1, len(str(messages[-1].content).split())),
                "output_tokens": max(1, len(text.split())),
                "total_tokens": max(1, len(str(messages[-1].content).split()))
                + max(1, len(text.split())),
            },
            response_metadata={"model_name": self.model_name, "finish_reason": "stop"},
        )
        return ChatResult(generations=[ChatGeneration(message=ai_msg)])

    def _stream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> Iterator[ChatGenerationChunk]:
        text = self._reply_text(messages)
        words = text.split(" ")
        for idx, word in enumerate(words):
            piece = word if idx == len(words) - 1 else f"{word} "
            chunk = ChatGenerationChunk(message=AIMessageChunk(content=piece))
            if run_manager:
                run_manager.on_llm_new_token(piece, chunk=chunk)
            yield chunk


class ChatGraphState(MessagesState):
    """Extends MessagesState with a serializable intent label (no model in state)."""

    intent: str


def build_integration_graph(model: BaseChatModel):
    """Build a two-node graph with dependency-injected chat model."""

    def classifier_node(state: ChatGraphState, config: RunnableConfig) -> dict[str, Any]:
        last_user = state["messages"][-1].content
        response = model.invoke(
            [
                SystemMessage(content="Output one word: explanation or task."),
                HumanMessage(content=f"Classify intent: {last_user}"),
            ],
            config=config,
        )
        return {"intent": str(response.content).strip()}

    def responder_node(state: ChatGraphState, config: RunnableConfig) -> dict[str, Any]:
        prompt = [
            SystemMessage(content=f"Answer concisely. User intent: {state['intent']}."),
            *state["messages"],
        ]
        response = model.invoke(prompt, config=config)
        return {"messages": [response]}

    builder = StateGraph(ChatGraphState)
    builder.add_node("classifier", classifier_node)
    builder.add_node("responder", responder_node)
    builder.add_edge(START, "classifier")
    builder.add_edge("classifier", "responder")
    builder.add_edge("responder", END)
    return builder.compile()


def main() -> None:
    """Run invoke, batch, and filtered message-streaming examples offline."""
    model = StreamingMockChatModel()
    app = build_integration_graph(model)

    initial_state: ChatGraphState = {
        "messages": [HumanMessage(content="How do I swap LLM providers in LangGraph?")],
        "intent": "",
    }

    # 1. Standard invoke
    result = app.invoke(initial_state, config={"tags": ["demo-invoke"]})
    assert result["intent"] == "explanation"
    assert "provider-agnostic" in str(result["messages"][-1].content)

    # 2. Batch invocation across independent prompts
    batch_inputs = [
        [HumanMessage(content="Classify intent: How does streaming work?")],
        [HumanMessage(content="Classify intent: Write a quick summary.")],
    ]
    batch_outputs = model.batch(batch_inputs)
    assert [str(m.content) for m in batch_outputs] == ["explanation", "task"]

    # 3. Graph-level token streaming, filtering out internal classifier chunks
    visible_chunks: list[str] = []
    hidden_nodes_seen: set[str] = set()
    for msg_chunk, metadata in app.stream(initial_state, stream_mode="messages"):
        node_name = metadata.get("langgraph_node", "")
        if node_name == "responder":
            visible_chunks.append(str(msg_chunk.content))
        else:
            hidden_nodes_seen.add(node_name)

    streamed_text = "".join(visible_chunks)
    assert streamed_text == str(result["messages"][-1].content)
    assert "explanation" not in streamed_text

    print("=== Chat Model Integration Offline Demo ===")
    print(f"Invoke intent        : {result['intent']}")
    print(f"Invoke reply         : {result['messages'][-1].content}")
    print(f"Batch results        : {[str(m.content) for m in batch_outputs]}")
    print(f"Streamed token count : {len(visible_chunks)}")
    print(f"Streamed reply       : {streamed_text}")
    print(f"Filtered node(s)     : {sorted(hidden_nodes_seen)}")
    print("All assertions passed!")


if __name__ == "__main__":
    main()

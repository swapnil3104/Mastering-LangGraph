"""07.02 — Google Gemini Provider Example (LangGraph >=1.0.0, LangChain >=1.0.0).

Demonstrates Google Gemini integration patterns inside LangGraph:
  - Portable multimodal `HumanMessage` content blocks
  - Safe conditional routing on `finish_reason="SAFETY"`
  - Reading normalized `AIMessage.usage_metadata`

Runs offline by default using a deterministic mock Gemini chat model.
To run live (requires `pip install langchain-google-genai` and `GOOGLE_API_KEY`):

    from langchain.chat_models import init_chat_model
    model = init_chat_model("google_genai:gemini-2.5-flash", temperature=0.0, timeout=30)
"""

from __future__ import annotations

from typing import Any, Literal
from typing_extensions import TypedDict

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.graph import END, START, StateGraph


def extract_text_content(content: Any) -> str:
    """Safely normalize string or multimodal block-list AIMessage content."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            str(block.get("text", ""))
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        ]
        return " ".join(p for p in parts if p)
    return str(content)


class MockGeminiChatModel(BaseChatModel):
    """Offline mock simulating Gemini multimodal responses & safety finish."""

    model_name: str = "gemini-2.5-flash"

    @property
    def _llm_type(self) -> str:
        return "mock-google-gemini"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        last_content = messages[-1].content if messages else ""
        flat_text = extract_text_content(last_content)
        if "trigger_safety" in flat_text.lower():
            ai_msg = AIMessage(
                content="",
                usage_metadata={"input_tokens": 25, "output_tokens": 0, "total_tokens": 25},
                response_metadata={"model_name": self.model_name, "finish_reason": "SAFETY"},
            )
            return ChatResult(generations=[ChatGeneration(message=ai_msg)])

        num_blocks = len(last_content) if isinstance(last_content, list) else 1
        ai_msg = AIMessage(
            content=f"Processed {num_blocks} content block(s) with Gemini long-context model.",
            usage_metadata={"input_tokens": 120, "output_tokens": 25, "total_tokens": 145},
            response_metadata={"model_name": self.model_name, "finish_reason": "STOP"},
        )
        return ChatResult(generations=[ChatGeneration(message=ai_msg)])


class GeminiState(TypedDict):
    """Graph state handling multimodal inputs and safety outcomes."""

    message_content: str | list[dict[str, Any]]
    status: str
    finish_reason: str
    answer: str
    total_tokens: int


def build_gemini_graph(model: BaseChatModel):
    """Compile a LangGraph with safe handling of Gemini finish_reason='SAFETY'."""

    def invoke_gemini_node(state: GeminiState) -> dict[str, Any]:
        reply = model.invoke([HumanMessage(content=state["message_content"])])
        usage = reply.usage_metadata or {}
        finish = str(reply.response_metadata.get("finish_reason", "UNKNOWN"))
        text = extract_text_content(reply.content)
        return {
            "finish_reason": finish,
            "answer": text,
            "total_tokens": int(usage.get("total_tokens", 0)),
        }

    def route_after_gemini(state: GeminiState) -> Literal["ok", "safety_refusal"]:
        if state["finish_reason"] == "SAFETY" or not state["answer"].strip():
            return "safety_refusal"
        return "ok"

    def ok_node(state: GeminiState) -> dict[str, Any]:
        return {"status": "ok"}

    def safety_refusal_node(state: GeminiState) -> dict[str, Any]:
        return {
            "status": "safety_refusal",
            "answer": "Response blocked by provider safety policy; please rephrase.",
        }

    builder = StateGraph(GeminiState)
    builder.add_node("gemini", invoke_gemini_node)
    builder.add_node("ok", ok_node)
    builder.add_node("safety_refusal", safety_refusal_node)

    builder.add_edge(START, "gemini")
    builder.add_conditional_edges(
        "gemini",
        route_after_gemini,
        {"ok": "ok", "safety_refusal": "safety_refusal"},
    )
    builder.add_edge("ok", END)
    builder.add_edge("safety_refusal", END)
    return builder.compile()


def main() -> None:
    """Verify multimodal input blocks and SAFETY finish routing offline."""
    app = build_gemini_graph(MockGeminiChatModel())

    # 1. Multimodal content blocks
    multimodal = [
        {"type": "text", "text": "Extract the total from this diagram."},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64,iVBORw0KGgo="}},
    ]
    out_mm = app.invoke(
        {
            "message_content": multimodal,
            "status": "",
            "finish_reason": "",
            "answer": "",
            "total_tokens": 0,
        }
    )
    assert out_mm["status"] == "ok"
    assert "2 content block(s)" in out_mm["answer"]
    assert out_mm["total_tokens"] == 145

    # 2. Safety-blocked response routes cleanly
    out_safe = app.invoke(
        {
            "message_content": "TRIGGER_SAFETY test case",
            "status": "",
            "finish_reason": "",
            "answer": "",
            "total_tokens": 0,
        }
    )
    assert out_safe["status"] == "safety_refusal"
    assert out_safe["finish_reason"] == "SAFETY"
    assert "safety policy" in out_safe["answer"]

    print("=== Google Gemini Integration Offline Demo ===")
    print(f"Case 1 (multimodal)   : status={out_mm['status']}, tokens={out_mm['total_tokens']}")
    print(f"Case 2 (safety block) : status={out_safe['status']}, finish={out_safe['finish_reason']}")
    print("All assertions passed!")


if __name__ == "__main__":
    main()

"""01 — LLM Fundamentals (LangGraph >=1.0.0, LangChain >=1.0.0).

Demonstrates core LLM runtime mechanics inside a stateful LangGraph workflow:
  - Token estimation & context-window budgeting (including output reserve)
  - Per-node sampling parameters (temperature=0.0 vs creative temperature)
  - Normalized `AIMessage.usage_metadata` accumulation across nodes
  - Detecting truncated outputs via `response_metadata["finish_reason"]`

Runs completely offline using a deterministic `BaseChatModel` subclass.
To switch to a real provider, replace `build_demo_model(...)` with:

    from langchain.chat_models import init_chat_model
    model = init_chat_model(
        "openai:gpt-4o-mini",
        temperature=0.0,
        max_tokens=128,
        timeout=30,
    )
    # Requires OPENAI_API_KEY in your environment.
"""

from __future__ import annotations

import math
import operator
from typing import Annotated, Any, Literal
from typing_extensions import TypedDict

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.graph import END, START, StateGraph


def estimate_tokens(text: str, safety_factor: float = 1.15) -> int:
    """Rough offline token estimator with safety margin for code/punctuation."""
    if not text:
        return 0
    raw = max(1, math.ceil(len(text) / 4))
    return math.ceil(raw * safety_factor)


def estimate_messages_tokens(messages: list[BaseMessage]) -> int:
    """Estimate total tokens across a sequence of role-tagged messages."""
    # Add ~4 tokens per message for chat-template role/framing overhead.
    return sum(estimate_tokens(str(msg.content)) + 4 for msg in messages)


class DeterministicFundamentalsModel(BaseChatModel):
    """Offline mock chat model simulating token usage and finish_reason."""

    model_name: str = "mock-gpt-fundamentals"
    temperature: float = 0.0
    max_tokens: int = 128

    @property
    def _llm_type(self) -> str:
        return "deterministic-fundamentals-mock"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        last_user = str(messages[-1].content) if messages else ""
        input_tokens = estimate_messages_tokens(messages)

        if "Classify this query" in last_user:
            text = "technical" if "stateless" in last_user.lower() else "general"
        elif self.temperature >= 0.5:
            text = (
                "Think of each LLM call like a pure function: you pass the full "
                "context in, and LangGraph remembers the state between turns."
            )
        else:
            text = (
                "LLM APIs are stateless; LangGraph persists conversation state "
                "using typed state schemas, reducers, and checkpointers."
            )

        # Simulate max_tokens truncation so callers can test finish_reason handling.
        approx_words = text.split()
        max_words = max(1, self.max_tokens)
        if len(approx_words) > max_words:
            text = " ".join(approx_words[:max_words])
            finish_reason = "length"
        else:
            finish_reason = "stop"

        output_tokens = max(1, len(text.split()))
        ai_msg = AIMessage(
            content=text,
            usage_metadata={
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
            },
            response_metadata={
                "model_name": self.model_name,
                "finish_reason": finish_reason,
                "temperature": self.temperature,
            },
        )
        return ChatResult(generations=[ChatGeneration(message=ai_msg)])


class FundamentalsState(TypedDict):
    """Typed graph state tracking context budgets and cumulative token usage."""

    prompt: str
    context_limit: int
    max_output_tokens: int
    estimated_input_tokens: int
    budget_ok: bool
    classification: str
    draft: str
    finish_reason: str
    usage_log: Annotated[list[dict[str, Any]], operator.add]
    error: str


def build_fundamentals_graph(
    classifier_model: BaseChatModel,
    writer_model: BaseChatModel,
):
    """Construct a LangGraph demonstrating budget checks & normalized usage."""

    def budget_check_node(state: FundamentalsState) -> dict[str, Any]:
        messages = [
            SystemMessage(content="You are a concise LangGraph tutor."),
            HumanMessage(content=state["prompt"]),
        ]
        est_in = estimate_messages_tokens(messages)
        fits = est_in + state["max_output_tokens"] <= state["context_limit"]
        if not fits:
            return {
                "estimated_input_tokens": est_in,
                "budget_ok": False,
                "error": (
                    f"Prompt ({est_in} tokens) + output reserve "
                    f"({state['max_output_tokens']}) exceeds limit "
                    f"({state['context_limit']})."
                ),
            }
        return {"estimated_input_tokens": est_in, "budget_ok": True, "error": ""}

    def route_after_budget(
        state: FundamentalsState,
    ) -> Literal["classify", "reject"]:
        return "classify" if state["budget_ok"] else "reject"

    def classify_node(state: FundamentalsState) -> dict[str, Any]:
        response = classifier_model.invoke(
            [
                SystemMessage(content="Reply with one word: technical or general."),
                HumanMessage(content=f"Classify this query: {state['prompt']}"),
            ]
        )
        usage = response.usage_metadata or {}
        return {
            "classification": str(response.content).strip(),
            "usage_log": [
                {
                    "node": "classify",
                    "input_tokens": usage.get("input_tokens", 0),
                    "output_tokens": usage.get("output_tokens", 0),
                    "finish_reason": response.response_metadata.get(
                        "finish_reason", "unknown"
                    ),
                }
            ],
        }

    def draft_node(state: FundamentalsState) -> dict[str, Any]:
        response = writer_model.invoke(
            [
                SystemMessage(
                    content=f"Explain clearly for a {state['classification']} reader."
                ),
                HumanMessage(content=state["prompt"]),
            ]
        )
        usage = response.usage_metadata or {}
        finish_reason = response.response_metadata.get("finish_reason", "unknown")
        return {
            "draft": str(response.content),
            "finish_reason": finish_reason,
            "usage_log": [
                {
                    "node": "draft",
                    "input_tokens": usage.get("input_tokens", 0),
                    "output_tokens": usage.get("output_tokens", 0),
                    "finish_reason": finish_reason,
                }
            ],
        }

    def reject_node(state: FundamentalsState) -> dict[str, Any]:
        return {"finish_reason": "budget_exceeded", "draft": ""}

    builder = StateGraph(FundamentalsState)
    builder.add_node("budget_check", budget_check_node)
    builder.add_node("classify", classify_node)
    builder.add_node("draft", draft_node)
    builder.add_node("reject", reject_node)

    builder.add_edge(START, "budget_check")
    builder.add_conditional_edges(
        "budget_check",
        route_after_budget,
        {"classify": "classify", "reject": "reject"},
    )
    builder.add_edge("classify", "draft")
    builder.add_edge("draft", END)
    builder.add_edge("reject", END)
    return builder.compile()


def main() -> None:
    """Run offline demonstrations for normal, oversized, and truncated calls."""
    # Swap these for init_chat_model(...) to call a live provider.
    classifier = DeterministicFundamentalsModel(temperature=0.0, max_tokens=16)
    writer = DeterministicFundamentalsModel(temperature=0.0, max_tokens=128)
    app = build_fundamentals_graph(classifier, writer)

    # 1. Normal execution with usage aggregation
    result = app.invoke(
        {
            "prompt": "Why are LLM API calls stateless in LangGraph?",
            "context_limit": 4096,
            "max_output_tokens": 128,
            "estimated_input_tokens": 0,
            "budget_ok": False,
            "classification": "",
            "draft": "",
            "finish_reason": "",
            "usage_log": [],
            "error": "",
        }
    )
    total_in = sum(entry["input_tokens"] for entry in result["usage_log"])
    total_out = sum(entry["output_tokens"] for entry in result["usage_log"])

    assert result["budget_ok"] is True
    assert result["classification"] == "technical"
    assert result["finish_reason"] == "stop"
    assert len(result["usage_log"]) == 2
    assert total_in > 0 and total_out > 0

    print("=== LLM Fundamentals Offline Demo ===")
    print(f"Estimated input tokens : {result['estimated_input_tokens']}")
    print(f"Classification         : {result['classification']}")
    print(f"Draft                  : {result['draft']}")
    print(f"Cumulative usage       : in={total_in}, out={total_out}, total={total_in + total_out}")

    # 2. Oversized prompt caught before calling the LLM
    oversized = app.invoke(
        {
            "prompt": "context " * 500,
            "context_limit": 256,
            "max_output_tokens": 64,
            "estimated_input_tokens": 0,
            "budget_ok": False,
            "classification": "",
            "draft": "",
            "finish_reason": "",
            "usage_log": [],
            "error": "",
        }
    )
    assert oversized["budget_ok"] is False
    assert oversized["finish_reason"] == "budget_exceeded"
    assert oversized["usage_log"] == []
    print(f"Oversized guard        : {oversized['error']}")

    # 3. Truncation detection when max_tokens is too small
    tiny_writer = DeterministicFundamentalsModel(temperature=0.6, max_tokens=5)
    trunc_app = build_fundamentals_graph(classifier, tiny_writer)
    truncated = trunc_app.invoke(
        {
            "prompt": "Why are LLM API calls stateless in LangGraph?",
            "context_limit": 4096,
            "max_output_tokens": 5,
            "estimated_input_tokens": 0,
            "budget_ok": False,
            "classification": "",
            "draft": "",
            "finish_reason": "",
            "usage_log": [],
            "error": "",
        }
    )
    assert truncated["finish_reason"] == "length"
    print(f"Truncated output       : '{truncated['draft']}' (finish_reason={truncated['finish_reason']})")
    print("All assertions passed!")


if __name__ == "__main__":
    main()

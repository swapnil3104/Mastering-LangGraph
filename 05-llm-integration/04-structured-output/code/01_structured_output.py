"""04 — Structured Output (LangGraph >=1.0.0, LangChain >=1.0.0).

Demonstrates typed, schema-validated LLM outputs driving LangGraph routing:
  - Pydantic v2 `BaseModel` with `Literal` enums & `Field(description=...)`
  - `model.with_structured_output(Schema, include_raw=True)`
  - Safe handling of `parsing_error` without crashing the graph
  - Reading normalized `usage_metadata` from `bundle["raw"]`

Runs offline by default using a deterministic mock model that implements
`with_structured_output()`. To switch to a real provider:

    from langchain.chat_models import init_chat_model
    model = init_chat_model("openai:gpt-4o-mini", temperature=0.0)
    # Requires OPENAI_API_KEY in your environment.
    # Then call model.with_structured_output(TicketTriage, method="json_schema", include_raw=True)
"""

from __future__ import annotations

from typing import Any, Literal
from typing_extensions import TypedDict

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable, RunnableLambda
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field, ValidationError


class TicketTriage(BaseModel):
    """Structured triage decision returned by the LLM."""

    rationale: str = Field(description="Brief justification BEFORE selecting category.")
    category: Literal["billing", "technical", "escalate"] = Field(
        description="Target queue for this support ticket."
    )
    confidence: float = Field(ge=0.0, le=1.0, description="Model confidence in [0, 1].")
    summary: str = Field(description="Concise one-line ticket summary.")


class MockStructuredChatModel(BaseChatModel):
    """Offline mock chat model supporting `with_structured_output`."""

    @property
    def _llm_type(self) -> str:
        return "mock-structured-chat"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        return ChatResult(
            generations=[
                ChatGeneration(
                    message=AIMessage(
                        content="Use with_structured_output() for typed responses.",
                        usage_metadata={"input_tokens": 18, "output_tokens": 7, "total_tokens": 25},
                    )
                )
            ]
        )

    def with_structured_output(
        self,
        schema: Any,
        *,
        method: str | None = None,
        include_raw: bool = False,
        **kwargs: Any,
    ) -> Runnable:
        def _invoke_structured(messages: list[BaseMessage]) -> Any:
            user_text = str(messages[-1].content).lower()
            raw_msg = AIMessage(
                content="structured_response",
                usage_metadata={"input_tokens": 22, "output_tokens": 14, "total_tokens": 36},
                response_metadata={"model_name": "mock-structured-v1", "finish_reason": "stop"},
            )
            # Simulate a schema validation error on malformed input test case
            if "corrupt_payload" in user_text:
                bad_payload = {"category": "unknown_queue", "confidence": 1.8}
                try:
                    parsed = schema.model_validate(bad_payload)
                    err = None
                except ValidationError as exc:
                    parsed = None
                    err = exc
            elif "invoice" in user_text or "refund" in user_text:
                parsed = schema.model_validate(
                    {
                        "rationale": "Customer mentions an invoice or refund.",
                        "category": "billing",
                        "confidence": 0.94,
                        "summary": "Billing inquiry regarding refund/invoice.",
                    }
                )
                err = None
            elif "crash" in user_text or "error" in user_text:
                parsed = schema.model_validate(
                    {
                        "rationale": "Customer reports a technical crash or error.",
                        "category": "technical",
                        "confidence": 0.91,
                        "summary": "Technical bug report.",
                    }
                )
                err = None
            else:
                parsed = schema.model_validate(
                    {
                        "rationale": "Request is ambiguous or requires human judgment.",
                        "category": "escalate",
                        "confidence": 0.62,
                        "summary": "Ambiguous request escalated to human agent.",
                    }
                )
                err = None

            if include_raw:
                return {"raw": raw_msg, "parsed": parsed, "parsing_error": err}
            if err is not None:
                raise err
            return parsed

        return RunnableLambda(_invoke_structured)


class TriageState(TypedDict):
    """Serializable state storing validated dict output and error strings."""

    ticket_text: str
    triage: dict[str, Any] | None
    parsing_error: str
    total_tokens: int
    handled_by: str
    resolution: str


def build_triage_graph(model: BaseChatModel):
    """Construct a structured-output triage router graph."""
    structured_llm = model.with_structured_output(
        TicketTriage,
        method="json_schema",
        include_raw=True,
    )

    def triage_node(state: TriageState) -> dict[str, Any]:
        messages = [
            SystemMessage(content="Classify the support ticket into the required schema."),
            HumanMessage(content=state["ticket_text"]),
        ]
        bundle = structured_llm.invoke(messages)
        usage = (bundle["raw"].usage_metadata or {}) if bundle.get("raw") else {}
        tokens = usage.get("total_tokens", 0)

        if bundle["parsing_error"] is not None:
            return {
                "triage": None,
                "parsing_error": str(bundle["parsing_error"]),
                "total_tokens": tokens,
            }

        parsed: TicketTriage = bundle["parsed"]
        return {
            # Store model_dump() dict so checkpointers serialize cleanly.
            "triage": parsed.model_dump(),
            "parsing_error": "",
            "total_tokens": tokens,
        }

    def route_ticket(
        state: TriageState,
    ) -> Literal["billing", "technical", "escalate", "repair_fallback"]:
        if state["parsing_error"] or state["triage"] is None:
            return "repair_fallback"
        return state["triage"]["category"]

    def billing_node(state: TriageState) -> dict[str, Any]:
        return {"handled_by": "billing", "resolution": "Routed to Billing queue."}

    def technical_node(state: TriageState) -> dict[str, Any]:
        return {"handled_by": "technical", "resolution": "Routed to Engineering support."}

    def escalate_node(state: TriageState) -> dict[str, Any]:
        return {"handled_by": "escalate", "resolution": "Assigned to senior human agent."}

    def repair_fallback_node(state: TriageState) -> dict[str, Any]:
        return {
            "handled_by": "repair_fallback",
            "resolution": "Caught schema validation error; queued for safe retry/review.",
        }

    builder = StateGraph(TriageState)
    builder.add_node("triage", triage_node)
    builder.add_node("billing", billing_node)
    builder.add_node("technical", technical_node)
    builder.add_node("escalate", escalate_node)
    builder.add_node("repair_fallback", repair_fallback_node)

    builder.add_edge(START, "triage")
    builder.add_conditional_edges(
        "triage",
        route_ticket,
        {
            "billing": "billing",
            "technical": "technical",
            "escalate": "escalate",
            "repair_fallback": "repair_fallback",
        },
    )
    for target in ("billing", "technical", "escalate", "repair_fallback"):
        builder.add_edge(target, END)
    return builder.compile()


def main() -> None:
    """Test billing, technical, and schema-error fallback routes offline."""
    app = build_triage_graph(MockStructuredChatModel())

    cases = [
        ("I need a refund on last month's invoice.", "billing"),
        ("The app hits an error and crash on login.", "technical"),
        ("CORRUPT_PAYLOAD trigger validation failure", "repair_fallback"),
    ]

    print("=== Structured Output Offline Demo ===")
    for text, expected in cases:
        out = app.invoke(
            {
                "ticket_text": text,
                "triage": None,
                "parsing_error": "",
                "total_tokens": 0,
                "handled_by": "",
                "resolution": "",
            }
        )
        assert out["handled_by"] == expected, f"Expected {expected}, got {out['handled_by']}"
        assert out["total_tokens"] == 36
        if expected == "repair_fallback":
            assert out["parsing_error"] != ""
        else:
            assert out["triage"] is not None
            assert 0.0 <= out["triage"]["confidence"] <= 1.0
        print(
            f"- handled_by={out['handled_by']:<15} tokens={out['total_tokens']} "
            f"error={'yes' if out['parsing_error'] else 'no'}"
        )

    print("All assertions passed!")


if __name__ == "__main__":
    main()

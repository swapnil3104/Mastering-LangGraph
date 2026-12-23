"""03 — Prompt Templates (LangGraph >=1.0.0, LangChain >=1.0.0).

Demonstrates safe, reusable prompt construction inside LangGraph nodes:
  - `ChatPromptTemplate.from_messages()` with escaped JSON braces
  - `.partial()` static policy binding (cache-friendly system prompt)
  - `FewShotChatMessagePromptTemplate` for consistent formatting
  - `MessagesPlaceholder(optional=True)` for multi-turn history
  - Single-pass variable binding that safely handles literal `{...}` in user text

Runs offline by default using a deterministic mock chat model.
To use a real provider instead:

    from langchain.chat_models import init_chat_model
    model = init_chat_model("openai:gpt-4o-mini", temperature=0.0)
    # Requires OPENAI_API_KEY in your environment.
"""

from __future__ import annotations

from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.prompts import (
    ChatPromptTemplate,
    FewShotChatMessagePromptTemplate,
    MessagesPlaceholder,
)
from langgraph.graph import END, START, MessagesState, StateGraph


def build_tutor_prompt() -> ChatPromptTemplate:
    """Create a reusable, few-shot, history-aware prompt template."""
    # Few-shot examples teach exact style & conciseness without fine-tuning.
    example_prompt = ChatPromptTemplate.from_messages(
        [
            ("human", "{example_q}"),
            ("ai", "{example_a}"),
        ]
    )
    few_shot = FewShotChatMessagePromptTemplate(
        example_prompt=example_prompt,
        examples=[
            {
                "example_q": "What is a LangGraph node?",
                "example_a": "A Python function that reads state and returns a partial state update dict.",
            },
            {
                "example_q": "What is a reducer?",
                "example_a": "A merge function (like add_messages) combining parallel or sequential updates.",
            },
        ],
    )

    # Literal JSON braces inside the template MUST be doubled: {{ and }}.
    # Static instructions stay in system message for provider prompt caching.
    template = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a {role}. Policy: {policy}. "
                'Example schema hint: {{"topic": "<short_name>"}}.',
            ),
            few_shot,
            MessagesPlaceholder(variable_name="history", optional=True),
            (
                "human",
                "<context>\n{context}\n</context>\n\nQuestion: {question}",
            ),
        ]
    )
    return template.partial(policy="Answer concisely from state facts and cite exact keys.")


class EchoPromptInspectorModel(BaseChatModel):
    """Offline mock model capturing exact rendered messages for assertions."""

    last_messages: list[BaseMessage] = []

    @property
    def _llm_type(self) -> str:
        return "echo-prompt-inspector-mock"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        self.last_messages = list(messages)
        latest_user = str(messages[-1].content) if messages else ""
        reply = (
            f"Based on your context ({len(messages)} total messages sent), "
            f"question received safely: {latest_user.splitlines()[-1]}"
        )
        return ChatResult(
            generations=[
                ChatGeneration(
                    message=AIMessage(
                        content=reply,
                        response_metadata={"finish_reason": "stop"},
                    )
                )
            ]
        )


class PromptState(MessagesState):
    """State holding retrieved context alongside conversation history."""

    role: str
    context: str
    question: str
    rendered_count: int


def build_prompt_graph(model: BaseChatModel, prompt: ChatPromptTemplate):
    """Compile a LangGraph node that renders `ChatPromptTemplate` cleanly."""

    def answer_node(state: PromptState) -> dict[str, Any]:
        # Single-pass binding: braces in `context` or `question` stay literal.
        rendered_messages = prompt.invoke(
            {
                "role": state["role"],
                "history": state["messages"],
                "context": state["context"],
                "question": state["question"],
            }
        ).to_messages()
        response = model.invoke(rendered_messages)
        return {
            "messages": [HumanMessage(content=state["question"]), response],
            "rendered_count": len(rendered_messages),
        }

    builder = StateGraph(PromptState)
    builder.add_node("answer", answer_node)
    builder.add_edge(START, "answer")
    builder.add_edge("answer", END)
    return builder.compile()


def main() -> None:
    """Verify few-shot expansion, history injection, and brace safety offline."""
    model = EchoPromptInspectorModel()
    prompt = build_tutor_prompt()
    app = build_prompt_graph(model, prompt)

    # Deliberately include braces & a pseudo-variable inside untrusted data.
    adversarial_context = '{"policy": "strict", "hint": "{do_not_expand}"}'
    prior_history: list[BaseMessage] = [
        HumanMessage(content="Hi, I am learning LangGraph."),
        AIMessage(content="Great! Ask me anything about nodes, state, or edges."),
    ]

    result = app.invoke(
        {
            "messages": prior_history,
            "role": "LangGraph tutor",
            "context": adversarial_context,
            "question": "How does {state} merging work?",
            "rendered_count": 0,
        }
    )

    # Expected: 1 system + 4 few-shot (2 pairs) + 2 history + 1 human = 8 messages
    assert result["rendered_count"] == 8
    assert isinstance(model.last_messages[0], SystemMessage)
    assert '{"topic": "<short_name>"}' in str(model.last_messages[0].content)
    assert "{do_not_expand}" in str(model.last_messages[-1].content)
    assert "{state}" in str(model.last_messages[-1].content)

    print("=== Prompt Templates Offline Demo ===")
    print(f"Rendered message count : {result['rendered_count']}")
    print(f"System message         : {model.last_messages[0].content}")
    print(f"Final user message     : {model.last_messages[-1].content}")
    print(f"Assistant reply        : {result['messages'][-1].content}")
    print("All assertions passed!")


if __name__ == "__main__":
    main()

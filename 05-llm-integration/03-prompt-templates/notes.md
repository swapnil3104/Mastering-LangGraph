# Notes — Prompt Templates

> Module: **05 — LLM Integration** | Lesson: **03 — Prompt Templates**

## 1. Introduction

Every LangGraph LLM node transforms structured graph state into a list of chat messages. Doing this with ad-hoc f-strings quickly causes subtle bugs: missing variables, unescaped JSON braces, leaked system instructions, duplicated boilerplate across nodes, and fragile unit tests. `ChatPromptTemplate` solves these problems with explicit, validated, composable message templates.

## 2. What Is the Concept

A **Prompt Template** is a reusable, parameterized blueprint that converts a dictionary of runtime variables (including lists of prior `BaseMessage` objects) into a `ChatPromptValue` (and list of `BaseMessage`s) ready for any `BaseChatModel`.

Key building blocks in `langchain_core.prompts`:
- `ChatPromptTemplate.from_messages(...)` — Role-aware message sequence template.
- `MessagesPlaceholder(...)` — Slot that splices an arbitrary list of `BaseMessage`s into the prompt.
- `FewShotChatMessagePromptTemplate` — Repeatable input/output example pairs for in-context learning.
- `.partial(...)` — Pre-fills known variables to specialize a base template cleanly.

## 3. Why It Is Important

- **Validation Before API Calls:** Missing required variables raise a `KeyError` locally before spending tokens or waiting on network latency.
- **Security Against Brace/Template Injection:** Treating user text as a bound variable value (never interpolating it directly into the template string) ensures `{system_var}` inside user input is rendered literally, not expanded.
- **Modularity & Reuse:** Store prompts as declarative constants or versioned YAML/Python modules separate from graph topology.
- **Role Discipline:** Keeps `system` instructions strictly separated from `human` inputs and `ai` history.

## 4. Core Concepts & Terminology

| Term | Meaning |
| :--- | :--- |
| **`ChatPromptTemplate`** | Ordered sequence of message templates (`system`, `human`, `ai`, `placeholder`). |
| **`MessagesPlaceholder`** | Injects a list of `BaseMessage` objects (e.g., conversation history or scratchpad). |
| **Input Variables** | Placeholders like `{topic}` validated automatically at `.invoke()` / `.format_messages()` time. |
| **Partial Variables** | Pre-bound static values or zero-arg callables (e.g., current UTC date). |
| **Few-Shot Examples** | Curated `(human, ai)` demonstrations guiding formatting, tone, or classification accuracy. |
| **Delimiter Framing** | Wrapping untrusted user/RAG text in explicit tags (e.g., `<document>...</document>`) to separate data from instructions. |

## 5. How It Works Internally

1. **Template Compilation:** `ChatPromptTemplate.from_messages([("system", "..."), ...])` parses `{variable}` placeholders using Python format-string syntax (or Jinja2/mustache when configured explicitly) and computes `input_variables`.
2. **Partial Application:** `.partial(k=v)` returns a new template with `k` moved from `input_variables` to `partial_variables`.
3. **Formatting:** When `.invoke({"question": "...", "history": [...]})` is called, each message template renders strictly from the supplied dict **in a single pass** (values are NOT recursively re-parsed as templates).
4. **Placeholder Expansion:** `MessagesPlaceholder` flattens the list of messages in place—so conversation history retains proper `HumanMessage` / `AIMessage` / `ToolMessage` roles.
5. **Output:** Returns a `ChatPromptValue`, whose `.to_messages()` yields `list[BaseMessage]` ready for `model.invoke(...)`.

## 6. Architecture & Execution Flow

```mermaid
flowchart LR
    STATE["Graph State<br/>(messages, persona, context)"] --> VAL["Validate Required Keys"]
    STATIC["Partial Variables<br/>(policy, version, date)"] --> TPL["ChatPromptTemplate<br/>(system + few-shot + MessagesPlaceholder + human)"]
    VAL --> TPL
    TPL --> MSG["ChatPromptValue<br/>(list[BaseMessage])"]
    MSG --> MODEL["BaseChatModel.invoke()"]
    MODEL --> OUT["AIMessage -> Graph State"]
```

## 7. Important APIs, Classes, Methods, and Parameters

- `ChatPromptTemplate.from_messages(messages)` — Accepts tuples like `("system", "...")`, `("human", "...")`, `("placeholder", "{history}")`, or explicit `MessagesPlaceholder` objects.
- `MessagesPlaceholder(variable_name: str, optional: bool = False, n_messages: int | None = None)` — Optional `n_messages` acts as a quick tail-slice when needed.
- `ChatPromptTemplate.partial(**kwargs)` — Pre-binds static strings or callables (e.g., `lambda: date.today().isoformat()`).
- `ChatPromptTemplate.format_messages(**kwargs)` — Renders directly to `list[BaseMessage]`.
- `FewShotChatMessagePromptTemplate(example_prompt=..., examples=[...])` — Composes structured in-context examples cleanly.

## 8. Syntax & Code Explanations

```python
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "You are a {role} assistant. Policy: {policy}. Follow rules strictly."),
        MessagesPlaceholder(variable_name="history", optional=True),
        ("human", "Context:\n<context>\n{context}\n</context>\n\nQuestion: {question}"),
    ]
).partial(policy="Answer only from <context> when provided.")

# Note: Literal JSON braces inside a template string MUST be doubled: {{ and }}.
# Variables containing braces (e.g. context='{"k": 1}') are SAFE and rendered verbatim.
messages = prompt.invoke(
    {
        "role": "LangGraph support",
        "history": [],
        "context": '{"env": "prod"}',
        "question": "What environment is this?",
    }
).to_messages()
```

Note the shorthand `("placeholder", "{history}")` is equivalent to `MessagesPlaceholder(variable_name="history", optional=True)` in LangChain `>=1.0.0`.

## 9. Step-by-Step Implementation

1. Define each node's prompt as a module-level `ChatPromptTemplate` constant (never hidden inside an anonymous f-string).
2. Pre-bind static policies or prompt versions using `.partial(...)`.
3. Add `MessagesPlaceholder(variable_name="history", optional=True)` for multi-turn nodes.
4. Delimit untrusted inputs (user text, retrieved chunks, web scrapes) with clear XML/markdown tags in the `human` message, never inside the `system` prompt.
5. Pass `prompt.invoke(variables).to_messages()` into `model.invoke(..., config=config)` inside your node (or compose `prompt | model` when no extra pre-processing is needed).

## 10. Practical Examples

See [code/01_prompt_templates.py](./code/01_prompt_templates.py) for a runnable offline LangGraph example featuring:

- `ChatPromptTemplate.from_messages()` with `.partial()` static policy binding.
- `FewShotChatMessagePromptTemplate` for consistent classification/formatting style.
- `MessagesPlaceholder` injecting prior conversation history cleanly.
- Safe handling of literal JSON braces (`{"policy": "strict"}`) inside user variables without crashing or expanding template keys.
- Notice: It uses `prompt.invoke(...).to_messages()` inside the node and shows how to inspect rendered messages for debugging.

## 11. Expected Output (Illustrative)

> *Note: `langgraph` is not preinstalled in this audit environment; illustrative output of running `python code/01_prompt_templates.py` with `langgraph>=1.0.0` and `langchain-core>=1.0.0`.*

```text
=== Prompt Templates Offline Demo ===
Rendered message count : 6
System message         : You are a LangGraph tutor. Policy: Cite exact state fields. Output JSON format: {"topic": "..."}.
Few-shot pairs included: 2
History message preserved: True
JSON brace safety check: passed
Assistant reply        : Based on your question about {"policy": "strict"}, state updates use partial dicts merged by reducers.
All assertions passed!
```

## 12. Real-World Applications

- **RAG Grounding Prompts:** Separating trusted system instructions from `<retrieved_docs>` chunks to reduce hallucination and indirect prompt injection.
- **Multi-Persona Copilots:** Using `.partial()` or dynamic `{role}` / `{tone}` bindings driven by `RunnableConfig` tenant metadata.
- **Strict Classification Nodes:** Using `FewShotChatMessagePromptTemplate` to anchor ambiguous edge cases without fine-tuning.

## 13. Advantages & Limitations

### Advantages
- Early local validation of missing prompt variables.
- Single-pass rendering eliminates format-string injection from user values containing `{...}`.
- Composable, testable, and easy to diff in Git code reviews.

### Limitations
- Literal `{` and `}` inside the template text itself must be doubled (`{{`, `}}`), which trips up developers pasting JSON examples.
- Prompt templates do **not** magically eliminate prompt injection against the LLM itself—delimiter framing is defense-in-depth, not a hard security boundary.
- Overly long few-shot prompts increase prefill cost and latency (especially if not prefix-cached).

## 14. Common Mistakes & Troubleshooting

- **Unescaped JSON in Template Strings:** Writing `("system", 'Return {"ok": true}')` raises `KeyError: '"ok"'`. Escape as `Return {{"ok": true}}`.
- **Interpolating User Input via f-string Before `ChatPromptTemplate`:** `f"User said: {user_input}"` passed into `ChatPromptTemplate` breaks safety and crashes on `{` in `user_input`. Always pass `user_input` as a **variable dict entry**!
- **Putting Untrusted Data in `SystemMessage`:** Gives retrieved documents or user input elevated instructional authority.
- **Forgetting `optional=True` on `MessagesPlaceholder`:** Causes `KeyError` on the first turn if `history` is omitted.

## 15. Best Practices

1. Never use f-strings to inject untrusted user text into a `ChatPromptTemplate` definition.
2. Keep system instructions static whenever possible so providers' **prompt caching** hits cleanly.
3. Wrap external/RAG text in XML tags (`<context>...</context>`) inside the `human` turn.
4. Unit test your rendered messages (`prompt.format_messages(...)`) directly—verify roles, order, and escaped JSON.
5. Version prompt constants explicitly (e.g., `TRIAGE_PROMPT_V2`) when running evals or A/B tests.

## 16. Comparison with Related Concepts

| Approach | Validation | Role Safety | Brace Injection Safety | Best For |
| :--- | :--- | :--- | :--- | :--- |
| Plain Python f-string | None | Manual | Poor | Quick throwaway scripts |
| `ChatPromptTemplate` | Automatic missing-key check | Native | Strong (single-pass binding) | Production LangGraph nodes |
| `FewShotChatMessagePromptTemplate` | Automatic | Native | Strong | Edge-case disambiguation |
| Raw `list[BaseMessage]` | Manual | Native | Total (no template parsing) | Simple direct-message nodes |

## 17. Key Takeaways

- Use `ChatPromptTemplate` for reusable, validated, role-safe prompts; escape literal template braces with `{{` / `}}`.
- Use `MessagesPlaceholder(optional=True)` to splice conversation history cleanly without flattening roles.
- Keep static instructions in `system` (cache-friendly) and untrusted inputs in tagged `human` variables.
- Prompt templates are easy to unit-test independently of any LLM call.

## 18. Interview Questions & Answers

**Q1: Why is `ChatPromptTemplate.from_messages([("human", "{text}")]).invoke({"text": "{secret}"})` safe against template injection?**
> `ChatPromptTemplate` performs single-pass substitution. Placeholder `{text}` is replaced with the literal string `"{secret}"`; the engine never re-parses the substituted value for additional placeholders. By contrast, constructing the template itself with an f-string `f"Answer: {user_input}"` before passing it to `ChatPromptTemplate` *is* vulnerable.

**Q2: How do you include a JSON example inside a `ChatPromptTemplate` system message without raising `KeyError`?**
> Double every literal curly brace (`{{"status": "ok"}}`). Alternatively, pass the JSON schema or example string as a `.partial(schema_example='{"status": "ok"}')` variable so no escaping is needed.

**Q3: What is the advantage of `MessagesPlaceholder` over string-joining chat history into a single `{history}` string?**
> `MessagesPlaceholder` preserves native message roles (`HumanMessage`, `AIMessage`, `ToolMessage`, tool call IDs) so the model uses its instruction-tuned chat format properly instead of trying to parse a flattened transcript.

**Q4: Why does putting dynamic timestamps or user data at the start of a `SystemMessage` hurt cost and latency?**
> Most cloud LLM providers cache identical prompt prefixes (prompt caching). Placing volatile data at the start invalidates the entire prefix cache on every call; put static instructions first and volatile state at the end (e.g., in the `human` turn).

**Q5: How do `prompt | model` (LCEL) and calling `prompt.invoke(...).to_messages()` inside a node differ?**
> Both produce identical results. Calling `prompt.invoke(...).to_messages()` explicitly inside a LangGraph node makes it easier to inspect/log token counts, apply `trim_messages()`, handle errors, and insert breakpoints during debugging.

## 19. Official Documentation & References

- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages)
- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Academy](https://academy.langchain.com/)

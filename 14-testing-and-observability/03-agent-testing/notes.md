# Notes — Agent Testing

> Module: **14 — Testing & Observability** | Lesson: **03 — Agent Testing**

## 1. Introduction

Agentic workflows differ from linear pipelines because the **LLM decides control flow at runtime**—choosing whether to call zero tools, one tool, multiple tools in parallel, or retry after reading a `ToolMessage`. **Agent testing** verifies that those cyclic reasoning loops follow safe trajectories, forward tool outputs faithfully, update message state correctly, and terminate within strict recursion bounds.

## 2. What Is the Concept

Agent testing evaluates a complete tool-calling loop (`agent -> tools -> agent -> END`) using **scripted fake chat models** for deterministic CI verification alongside **trajectory assertions** that check *which* nodes ran, *which* tools were invoked, in *what* order, and with *what* arguments.

## 3. Why It Is Important

- **Two agents can reach the same answer differently:** An agent that calls `delete_order` before `verify_identity` is broken even if the final wording looks polite.
- **Deterministic reproduction of rare paths:** Live models rarely emit malformed or looping tool calls on demand; a scripted fake model reproduces them 100% of the time.
- **Prevents runaway billing loops:** Testing `recursion_limit` proves an infinite tool-call loop terminates cleanly with `GraphRecursionError` instead of draining API credits.
- **Zero-cost regression testing:** Verifies the entire `StateGraph` + `ToolNode` + `add_messages` loop without paying for tokens.

## 4. Core Concepts & Terminology

- **Trajectory:** The ordered sequence of visited graph nodes (e.g., `["agent", "tools", "agent"]`) and/or tool calls (e.g., `["lookup_order", "calculate_refund"]`).
- **Scripted fake chat model:** A test double returning a pre-defined queue of `AIMessage` objects (including `tool_calls`) while recording every received prompt/history for inspection.
- **Exact vs. unordered trajectory matching:**
  - *Strict/exact:* Order and multiplicity must match exactly (critical for workflows like `authenticate -> charge`).
  - *Unordered/subset:* Required tools must appear regardless of call order (useful for independent lookups).
- **`ToolNode` & `tools_condition`:** Standard `langgraph.prebuilt` helpers executing requested tools and routing back to `"agent"` or `END`.
- **`GraphRecursionError`:** Exception raised when a cyclic graph exceeds `config["recursion_limit"]` (default 25).
- **High-level vs. explicit agent API:** `from langchain.agents import create_agent` is the current high-level constructor in LangChain v1+, replacing deprecated `langgraph.prebuilt.create_react_agent`; custom `StateGraph` + `ToolNode` remains ideal when you need custom edges or full testing control.

## 5. How It Works Internally

1. `HumanMessage` enters `AgentState.messages` via the `add_messages` reducer.
2. The `agent` node passes the conversation history to the model (or fake model), returning an `AIMessage`.
3. `tools_condition` checks `last_message.tool_calls`:
   - If non-empty → routes to `tools` (`ToolNode`).
   - If empty → routes to `END`.
4. `ToolNode` executes each requested tool (in parallel where applicable) and emits matching `ToolMessage` objects tagged with the corresponding `tool_call_id`.
5. Execution returns to `agent` until the model emits a plain `AIMessage` or `recursion_limit` is exceeded.

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    U["HumanMessage input"] --> AG["agent node (ScriptedFakeChatModel)"]
    AG --> COND{"tools_condition"}
    COND -- "has tool_calls" --> TN["tools node (ToolNode)"]
    TN --> LIM{"Within recursion_limit?"}
    LIM -- "Yes" --> AG
    LIM -- "No" --> ERR["GraphRecursionError"]
    COND -- "no tool_calls" --> ENDNODE["END: Assert trajectory and messages"]
```

## 7. Important APIs / Classes / Methods / Parameters

| API / Class | Module | Purpose |
| :--- | :--- | :--- |
| `add_messages` | `langgraph.graph.message` | Reducer that appends messages and merges updates by `id`. |
| `ToolNode(tools)` | `langgraph.prebuilt` | Dispatches `AIMessage.tool_calls` and appends `ToolMessage` results. |
| `tools_condition` | `langgraph.prebuilt` | Routes to `"tools"` when `tool_calls` exist, otherwise `END`. |
| `GraphRecursionError` | `langgraph.errors` | Verifies infinite loop protection when `recursion_limit` is hit. |
| `graph.stream(..., stream_mode="updates")` | `CompiledStateGraph` | Captures exact sequence of visited node names for trajectory assertions. |
| `GenericFakeChatModel` | `langchain_core.language_models.fake_chat_models` | Built-in fake chat model option for `create_agent` or LCEL pipelines. |

## 8. Syntax & Code Explanations

```python
def extract_tool_trajectory(messages: Sequence[BaseMessage]) -> list[str]:
    trajectory: list[str] = []
    for msg in messages:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            for call in msg.tool_calls:
                trajectory.append(call["name"])
    return trajectory
```

Checking *both* node trajectory via `stream_mode="updates"` (`["agent", "tools", "agent"]`) and tool trajectory via `extract_tool_trajectory` (`["lookup_order", "calculate_refund"]`) verifies both graph topology and tool-dispatch order.

## 9. Step-by-Step Implementation

1. **Inject the model dependency:** Accept `model` as a parameter in your graph builder instead of instantiating a live chat model globally.
2. **Author a scripted fake sequence:** Supply `AIMessage(content="", tool_calls=[...])` followed by a final `AIMessage(content="...")`.
3. **Stream updates to record node visits:** Iterate over `graph.stream(..., stream_mode="updates")` to capture visited node keys.
4. **Assert tool trajectory and arguments:** Verify tool names, argument dicts, and resulting `ToolMessage.content` entries.
5. **Inspect what the model saw:** Assert `fake_llm.calls[1]` contains the `ToolMessage` returned from step 1.
6. **Test runaway loop safety:** Supply repeated tool-calling turns with `recursion_limit=5` and assert `GraphRecursionError`.

## 10. Practical Examples

See the complete runnable offline script at [code/01_agent_testing.py](./code/01_agent_testing.py). It verifies:
- `test_single_tool_trajectory`: node order `["agent", "tools", "agent"]`, tool trajectory `["lookup_order"]`, and call count `2`.
- `test_multi_tool_sequence_and_state`: multiple tool calls in a single turn and ordered `ToolMessage` results.
- `test_recursion_limit_stops_runaway_loop`: confirms `GraphRecursionError` halts endless loops cleanly.

```bash
pytest 14-testing-and-observability/03-agent-testing/code/01_agent_testing.py
```

## 11. Expected Output

*Illustrative Output (when executed in an environment with `langgraph>=1.0.0` installed):*

```text
PASS: test_single_tool_trajectory
PASS: test_multi_tool_sequence_and_state
PASS: test_recursion_limit_stops_runaway_loop
All 3 agent tests passed.
```

## 12. Real-World Applications

- **Order-management agents:** Ensure refund calculations only execute after order lookup succeeds.
- **Compliance & RBAC agents:** Verify sensitive write tools are never called out of sequence.
- **Multi-step research agents:** Confirm parallel search tool calls all feed back into synthesis properly.

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Deterministic, repeatable multi-turn tests | Scripted fakes do not test whether a *real* LLM picks the right tool |
| Verifies exact `tool_call_id` matching and recursion limits | Requires updating scripts when prompt/state contracts evolve |
| Catches subtle state-accumulation bugs | Must be paired with live-model evaluation suites (Lesson 07) |

## 14. Common Mistakes & Troubleshooting

- **Missing `tool_call_id` / mismatched `id`:** Scripted `AIMessage.tool_calls` must include unique `"id"` fields so `ToolNode` can correlate each `ToolMessage`.
- **Exhausted fake response queue:** If your agent unexpectedly loops one extra time, a fake model raising an explicit `RuntimeError` immediately reveals the extra call.
- **Testing only the final string:** Ignoring tool trajectories misses silent bugs where an agent skipped a required verification tool or called a tool twice.
- **Using deprecated `create_react_agent`:** On `langgraph>=1.0.0` + `langchain>=1.0.0`, use `from langchain.agents import create_agent` or an explicit `StateGraph` + `ToolNode`.

## 15. Best Practices

- Keep agent tests split into **offline scripted tests** (every PR) and **live evaluation runs** (nightly or release gates).
- Choose strict vs. unordered trajectory assertions intentionally based on whether order matters for safety or correctness.
- Always set an explicit `recursion_limit` in tests for cyclic graphs so buggy loops fail fast.
- Assert on `ToolMessage` contents and recorded `fake_llm.calls`—not just the final `AIMessage.content`.

## 16. Comparison with Related Concepts

| Assertion Style | Checks | Best For | Brittleness |
| :--- | :--- | :--- | :--- |
| **Final Output Check** | Last `AIMessage.content` | Formatting & basic grounding | Low |
| **State Invariant Check** | Fields in `AgentState` | Ledger/DB/flag integrity | Low |
| **Unordered Trajectory** | Set of tools called | Independent parallel lookups | Medium |
| **Exact Trajectory** | Exact node/tool sequence | Auth/payment/safety ordering | High (intentional) |

## 17. Key Takeaways

- Model injection + scripted `AIMessage` queues turn stochastic agent loops into deterministic CI tests.
- Combine node-visit tracking (`stream_mode="updates"`), tool-call extraction, and `ToolMessage` assertions.
- Always verify `recursion_limit` halts runaway cycles with `GraphRecursionError`.

## 18. Interview Questions & Answers

1. **Q: Why is testing only the final text output insufficient for tool-calling agents?**
   **A:** An agent may fabricate an answer without calling the authoritative tool, call the wrong tool with bad arguments, or execute side-effectful tools out of order. Trajectory assertions catch all three issues.
2. **Q: How do you test an agent loop deterministically without spending LLM tokens?**
   **A:** Inject a fake chat model that replays scripted `AIMessage` turns (including `tool_calls`) and records incoming message lists, paired with real or mocked `@tool` nodes.
3. **Q: When should you prefer unordered vs. exact trajectory matching?**
   **A:** Use exact matching when ordering affects correctness or safety (e.g., `verify_user` before `issue_refund`). Use unordered/subset matching when parallel tool calls are interchangeable (e.g., searching docs and FAQ).
4. **Q: What happens when a LangGraph agent enters an infinite tool-calling loop?**
   **A:** Once executed super-steps exceed `config["recursion_limit"]` (default 25), the runtime raises `GraphRecursionError`, stopping runaway execution and token spend.
5. **Q: What is the modern replacement for `langgraph.prebuilt.create_react_agent`?**
   **A:** `from langchain.agents import create_agent` in LangChain v1+, or building an explicit `StateGraph` with `ToolNode` and `tools_condition` when custom topology is needed.

## 19. Official Documentation & References

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)

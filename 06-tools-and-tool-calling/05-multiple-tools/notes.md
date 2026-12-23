# Notes — Multiple Tools

> Module: **06 — Tools & Tool Calling** | Lesson: **05 — Multiple Tools**

## 1. Introduction

Real-world agents rarely rely on a single function. A travel assistant needs flights, hotels, weather, currency rates, and visa rules. An engineering copilot needs Git commits, CI logs, issue search, and metrics queries. Once you bind **multiple tools** to the same model, accuracy, latency, and safety depend heavily on *how* those tools are designed and executed together.

---

## 2. What Is the Concept?

**Multi-tool orchestration** covers two tightly linked skills:
1. **Disambiguation:** Designing tool names, parameters, and docstrings so the LLM consistently selects the *intended* tool(s) and avoids confusing near-duplicates.
2. **Coordinated Execution:** Deciding when multiple calls in one turn should run **in parallel** (low latency, independent reads) versus **sequentially** (dependent inputs or non-commutative writes).

---

## 3. Why It Is Important

- **Latency reduction:** Calling 3 independent APIs in parallel cuts round-trip wait time from `t1 + t2 + t3` to `max(t1, t2, t3)`.
- **Fewer LLM turns:** Parallel tool calling lets the model gather all needed facts in Turn 1 and synthesize in Turn 2, saving tokens and inference cost.
- **Higher accuracy:** Clear tool boundaries prevent the model from calling a billing tool when the user asked about shipping.
- **Safety:** Separating read-only tools from mutating tools prevents accidental concurrent side effects.

---

## 4. Core Concepts & Terminology

| Concept | Meaning |
| :--- | :--- |
| **Parallel tool calls** | One `AIMessage` containing 2+ entries in `tool_calls`, executed concurrently by `ToolNode`. |
| **Sequential tool chaining** | Multiple turns where Round 2's `tool_calls` consume values returned in Round 1's `ToolMessage`s. |
| **Namespacing** | Prefixing tool names by domain (`billing_get_invoice`, `shipping_track_package`). |
| **Semantic overlap** | When two tools have vague, competing descriptions (e.g., `search_data` vs `lookup_info`), causing erratic routing. |
| **Tool choice** | Provider hint passed to `bind_tools(..., tool_choice="auto" | "any" | "<name>")`. |
| **`parallel_tool_calls`** | Provider kwarg (on supported models like OpenAI) disabling simultaneous multi-call emission when strict step-by-step execution is needed. |
| **Result aggregation** | Reading all `ToolMessage`s for a turn (often keyed by `tool_call_id` or `name`) and synthesizing one coherent answer. |

---

## 5. How It Works Internally

1. `llm.bind_tools([t1, t2, t3, ...])` injects every tool's JSON Schema into the same prompt window.
2. On Turn 1, the LLM inspects the user prompt and decides whether to emit 0, 1, or N `tool_calls`.
3. Every `tool_call` in that single `AIMessage` receives its own unique `id`.
4. `ToolNode` dispatches all N calls concurrently (thread pool for sync, `asyncio.gather` for async).
5. `ToolNode` returns N `ToolMessage` objects—each linked back to its originating `tool_call_id`.
6. The model node receives the full history (`AIMessage` + all N `ToolMessage`s) and aggregates them into either a follow-up `tool_call` round or a final `AIMessage`.

> **Critical invariant:** Providers require **all N** `ToolMessage`s to be present before the next model turn. Dropping even one `ToolMessage` invalidates the conversation state on OpenAI/Anthropic/Gemini.

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    U["HumanMessage:\n'Plan my Tokyo trip briefing'"] --> M["Model Node\n(4 tools bound)"]
    M --> TC{"AIMessage with\n3 parallel tool_calls"}
    TC --> T1["flights_search\n(call_1)"]
    TC --> T2["weather_forecast\n(call_2)"]
    TC --> T3["fx_convert\n(call_3)"]
    T1 --> AGG["ToolNode collects\n3 ToolMessages"]
    T2 --> AGG
    T3 --> AGG
    AGG --> M2["Model Node\n(Aggregates & synthesizes)"]
    M2 --> OUT["Final AIMessage:\nUnified Tokyo briefing"]
```

---

## 7. Important APIs, Classes, Methods & Parameters

- **`llm.bind_tools(tools, tool_choice=..., parallel_tool_calls=...)`**
  - `tool_choice="auto"` (default): LLM picks 0, 1, or many tools.
  - `tool_choice="any"` / `"required"`: Forces at least one tool call.
  - `tool_choice="flights_search"`: Forces that specific tool.
  - `parallel_tool_calls=False`: Supported by select providers (e.g., OpenAI) to emit at most one call per turn.
- **`ToolNode(tools)`**: Automatically runs multiple `tool_calls` in a single `AIMessage` in parallel.
- **`ToolMessage.name` & `ToolMessage.tool_call_id`**: Essential metadata for attributing and aggregating multiple results.

---

## 8. Syntax & Code Explanations

```python
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode

# Namespaced tools with crisp, mutually exclusive boundaries
@tool
def flights_get_cheapest(origin: str, destination: str) -> str:
    """Search cheapest round-trip airfare. Do NOT use for hotels or weather."""
    return f"{origin} -> {destination}: $640 round-trip"

@tool
def weather_get_forecast(city: str) -> str:
    """Return 3-day weather forecast for a destination city."""
    return f"{city}: 19C-23C, mostly clear"

@tool
def fx_get_rate(base: str, quote: str) -> str:
    """Return live FX exchange rate between two ISO currency codes."""
    return f"1 {base} = 150.00 {quote}"

tool_node = ToolNode([flights_get_cheapest, weather_get_forecast, fx_get_rate])
```

Notice the **negative guidance** (`"Do NOT use for hotels or weather."`). Explicit boundary notes sharply reduce misrouting when tool catalogs exceed ~6–10 tools.

---

## 9. Step-by-Step Implementation

1. Group tools by domain and apply consistent `domain_action_object` naming.
2. Audit every pair of tool descriptions to eliminate overlapping verbs ("get info", "search").
3. Add explicit scope boundaries ("Use this for X; use `other_tool` for Y") where confusion is plausible.
4. Bind the toolkit via `llm.bind_tools(tools)`.
5. Wire `ToolNode(tools)` into your `StateGraph` with `tools_condition`.
6. Ensure your synthesis step reads **all** `ToolMessage`s from the current round before producing the final response.
7. Handle partial failure: if 1 of 3 parallel calls fails (returns `status="error"`), still summarize the 2 successful calls and clearly note the missing piece.

---

## 10. Practical Examples

See [code/01_multiple_tools.py](./code/01_multiple_tools.py). It implements:
- Four distinct namespaced tools (`flights_get_cheapest`, `weather_get_forecast`, `fx_get_rate`, `hotels_get_average_rate`).
- An offline `TripBriefingChatModel` emitting 3 parallel `tool_calls` in Turn 1 (deliberately skipping the irrelevant hotel tool!).
- Full `StateGraph` + `ToolNode` + `tools_condition` execution.
- Deterministic aggregation verifying all 3 `tool_call_id`s are returned and synthesized, and confirming the 4th irrelevant tool was *not* called.

---

## 11. Expected Output

> **Illustrative Output:** `langgraph` and `langchain` are not preinstalled in this audit environment. Running `python 06-tools-and-tool-calling/05-multiple-tools/code/01_multiple_tools.py` with `langgraph>=1.0.0` and `langchain>=1.0.0` produces:

```text
=== Parallel Multi-Tool Execution ===
Round 1 tool calls emitted: ['flights_get_cheapest', 'weather_get_forecast', 'fx_get_rate']
Returned ToolMessages: 3
  - [call_fl_1] flights_get_cheapest: SFO -> Tokyo: $680 round-trip
  - [call_wx_1] weather_get_forecast: Tokyo: 19C-23C, mostly clear
  - [call_fx_1] fx_get_rate: 1 USD = 150.00 JPY

=== Final Aggregated Briefing ===
Tokyo trip briefing:
- Flights: SFO -> Tokyo: $680 round-trip
- Weather: Tokyo: 19C-23C, mostly clear
- FX Rate: 1 USD = 150.00 JPY
Irrelevant tool 'hotels_get_average_rate' invoked? False
All assertions passed!
```

---

## 12. Real-World Applications

- **Executive briefing agents:** Simultaneously pull calendar events, urgent emails, Jira blockers, and KPI snapshots.
- **E-commerce comparison assistants:** Query price, stock, reviews, and shipping estimate across multiple endpoints in one round.
- **Financial due diligence:** Gather earnings summary, SEC filings, analyst rating, and peer multiples in parallel.
- **Incident war-room bots:** Concurrently query error rates, recent deployments, and pod health during an outage.

---

## 13. Advantages & Limitations

### Advantages
- Significant wall-clock speedup on I/O-bound multi-tool tasks.
- Fewer LLM reasoning round-trips lower cost and latency.
- Clean namespacing scales maintainable codebases as tool counts grow.

### Limitations
- **Prompt bloat:** Binding 30–100 tools consumes thousands of tokens on *every* turn and degrades tool-selection accuracy (motivates Lesson 06: Dynamic Tool Selection).
- **Race conditions on writes:** Running two mutating tools in parallel (e.g., `update_balance` twice) can produce conflicting states unless serialized or locked.
- **All-or-nothing provider contract:** One unreturned `tool_call_id` breaks the next model call.

---

## 14. Common Mistakes & Troubleshooting

1. **Overlapping generic names:** Naming tools `search_1`, `search_2`, or `get_data` guarantees misrouting. Use `domain_verb_noun`.
2. **Allowing parallel calls on dependent or mutating actions:** Do not let `cancel_order` and `refund_order` race in parallel when order matters—enforce sequencing or group them inside one atomic tool.
3. **Only reading `messages[-1]` when synthesizing in a custom node:** When 3 parallel `ToolMessage`s arrive, `messages[-1]` is only the *last* one! Collect all `ToolMessage`s after the most recent `AIMessage`.
4. **Ignoring partial failures:** If `fx_get_rate` errors while flights and weather succeed, present the flights/weather data and transparently flag the missing FX rate.
5. **Binding every tool in the company to one agent:** Past ~10–15 tools, switch to dynamic tool selection (Lesson 06) or multi-agent routing.

---

## 15. Best Practices

- Keep a single agent's active toolset small (ideally **3–10 focused tools**).
- Apply strict `domain_verb_noun` namespacing across teams.
- Add brief negative guidance when two tools share keywords.
- Make read-only tools pure/thread-safe so parallel `ToolNode` dispatch is safe.
- Aggregate results explicitly by `tool_call_id` (not positional index), because parallel executions can finish in varying orders.

---

## 16. Comparison with Related Concepts

| Pattern | Round Trips | Latency | Tool Selection Risk | Best Use Case |
| :--- | :--- | :--- | :--- | :--- |
| **Single tool** | 2 | Lowest | None | Simple focused lookup |
| **Parallel multi-tool** | 2 | Low (`max(t_i)`) | Medium (needs crisp schemas) | Independent read-only queries |
| **Sequential chaining** | N+1 | Higher (`sum(t_i)`) | Medium–High | Dependent steps (`id` from step 1 → step 2) |
| **Dynamic tool selection** | 2–3 | Low–Medium | Low (smaller per-turn menu) | Large catalogs (15–100+ tools) |

---

## 17. Key Takeaways

- Clear namespacing and non-overlapping docstrings are your primary lever for multi-tool accuracy.
- `ToolNode` executes independent `tool_calls` in a single `AIMessage` concurrently.
- Always correlate and aggregate `ToolMessage`s by `tool_call_id`, never by assuming order.
- Restrict mutating/dependent operations from racing in parallel.

---

## 18. Interview Questions & Answers

**Q1: Why is `domain_verb_noun` naming helpful when binding many tools?**
> **A:** Names like `billing_get_invoice` and `shipping_get_status` act as strong semantic anchors in the model's attention, sharply reducing collisions compared to generic names like `get_info` or `lookup`.

**Q2: What breaks if a custom synthesis node only inspects `state["messages"][-1]` after a parallel tool turn?**
> **A:** In a 3-tool parallel fan-out, `ToolNode` appends 3 `ToolMessage`s. Reading only `[-1]` silently discards the first two tool results. You must collect all contiguous `ToolMessage`s following the originating `AIMessage`.

**Q3: When should you disable parallel tool calls?**
> **A:** When tools have strict ordering dependencies, mutate the same shared resource (double-writes/race conditions), or must be individually approved by a human before proceeding.

**Q4: How does binding 50 tools at once hurt both cost and accuracy?**
> **A:** Every tool's full JSON Schema is tokenized and billed on *every* model call (latency + token cost), and competing descriptions dilute model attention, increasing wrong-tool selection and malformed arguments.

**Q5: How do you handle partial failure in a parallel 3-tool fan-out?**
> **A:** With `handle_tool_errors=True` (or a custom handler), the failing tool emits `ToolMessage(status="error")` while the other two succeed normally. The model receives all three `ToolMessage`s and can still deliver a partial answer noting which source failed—or retry only the failed call.

---

## 19. Official Documentation & References

- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools)
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)

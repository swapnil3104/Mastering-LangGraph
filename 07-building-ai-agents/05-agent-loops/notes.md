# Notes — Agent Loops

> Module: **07 — Building AI Agents** | Lesson: **05**

---

## 1. Introduction

In traditional web services, an infinite `while True` loop pegs a CPU core. In an AI agent, an infinite reasoning loop **burns real money in LLM tokens**, **hammers external APIs**, and **leaves users staring at a spinner until a gateway times out**. Designing safe, predictable **agent loops** is therefore a mandatory production skill — not an afterthought.

---

## 2. What Is the Concept?

An **agent loop** is any cyclic path in a graph where control returns to a decision-making node (`agent -> tools -> agent`, `generator -> critic -> generator`, or `executor -> replanner -> executor`). Safe loop engineering wraps every cycle in **defense-in-depth termination layers**:

1. **Goal Completion (Normal Exit):** The model stops requesting tools or a verifier approves the output.
2. **No-Progress / Cycle Guard (Smart Early Exit):** Detects repeated identical `(tool, args)` calls or stalled state.
3. **Soft Domain Budget (Graceful Exit):** Tracks `iterations`, `tool_calls`, or `tokens` in state and routes to a `fallback` node with a partial answer.
4. **Hard Runtime Cap (`recursion_limit`):** LangGraph's built-in circuit breaker raising `GraphRecursionError`.

---

## 3. Why It Is Important

- **Cost Containment:** Caps worst-case spend per user request even if a model gets stuck.
- **Better UX:** A graceful partial response ("I completed 2 of 3 checks before hitting the step cap") beats an HTTP 500 `GraphRecursionError`.
- **Rate-Limit & Side-Effect Protection:** Stops stuck agents from flooding search APIs or creating duplicate tickets.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **Superstep** | One execution step in LangGraph's runtime; every node transition increments the step counter. |
| **`recursion_limit`** | Invocation config key (`config={"recursion_limit": N}`, default `25`) limiting total supersteps. |
| **`GraphRecursionError`** | Exception (`langgraph.errors.GraphRecursionError`) raised when `recursion_limit` is reached. |
| **Cycle / Duplicate Fingerprint** | Canonical key `(tool_name, json.dumps(args, sort_keys=True))` used to detect repeated identical actions. |
| **Soft Budget** | State counter (`iterations >= max_iterations`) routing cleanly to a fallback/summary node instead of crashing. |
| **No-Progress Condition** | Two or more consecutive iterations that add no new information or fail the same check. |

---

## 5. How It Works Internally

Let's count supersteps on a standard ReAct loop with `N` tool rounds:
- `agent` (1) → `tools` (2) → `agent` (3) → `tools` (4) → `agent` (5, final)
- Formula: roughly `2 * N + 1` supersteps (add any pre/post nodes on top).
- So `recursion_limit=6` allows **2 tool rounds** and fails on the 3rd!

By checking **soft limits inside your conditional router *before* routing to `"tools"`**, you terminate gracefully at the exact moment a budget or duplicate is hit, leaving `recursion_limit` strictly as an outer safety net for programming bugs (e.g., an accidental unconditional cycle).

---

## 6. Architecture & Execution Flow

```mermaid
flowchart TD
    S(["START"]) --> A["agent node<br/>iterations += 1"]
    A --> G{"Loop Guard Router"}
    G -- "No tool_calls" --> E(["END<br/>Success"])
    G -- "Duplicate call" --> FB["fallback node<br/>Report reason & stop"]
    G -- "iterations >= max" --> FB
    G -- "Within budget & novel" --> T["tools (ToolNode)"]
    T --> A
    FB --> E
```

---

## 7. Important APIs, Classes, Methods & Parameters

### Current APIs (`langgraph>=1.0.0`, `langchain>=1.0.0`)

| API | Package | Purpose |
| :--- | :--- | :--- |
| `config={"recursion_limit": N}` | Invocation config | Hard cap on supersteps (default `25`). |
| `GraphRecursionError` | `langgraph.errors` | Exception raised when `recursion_limit` is exceeded. |
| `ModelCallLimitMiddleware(run_limit=...)` | `langchain.agents.middleware` | Prebuilt limit hook for `create_agent`. |
| `ToolCallLimitMiddleware(run_limit=...)` | `langchain.agents.middleware` | Prebuilt tool-call limit hook for `create_agent`. |
| `RemainingSteps` | `langgraph.managed` | Managed channel exposing remaining supersteps inside a node (great for telling the LLM "wrap up now!"). |

> **Deprecation Note:** `langgraph.prebuilt.create_react_agent` is deprecated in LangGraph v1. Prefer `langchain.agents.create_agent` with `ModelCallLimitMiddleware` / `ToolCallLimitMiddleware`, or a custom `StateGraph` loop guard.

---

## 8. Syntax & Code Explanations

```python
import json
from typing import Literal
from langchain_core.messages import AIMessage
from langgraph.graph import END

def call_fingerprint(tool_call: dict) -> str:
    return f"{tool_call['name']}:{json.dumps(tool_call.get('args', {}), sort_keys=True)}"

def loop_guard(state: LoopState) -> Literal["tools", "fallback", "__end__"]:
    last = state["messages"][-1]
    if not isinstance(last, AIMessage) or not last.tool_calls:
        return END

    if state["iterations"] >= state["max_iterations"]:
        return "fallback"

    seen = set(state["seen_calls"])
    if any(call_fingerprint(tc) in seen for tc in last.tool_calls):
        return "fallback"

    return "tools"
```

Notice `json.dumps(..., sort_keys=True)`: it ensures `{"a": 1, "b": 2}` and `{"b": 2, "a": 1}` hash to the **same** fingerprint.

---

## 9. Step-by-Step Implementation

1. Define typed state fields: `iterations`, `max_iterations`, `seen_calls`, `stop_reason`.
2. Increment `iterations` inside the `agent` node (and record `seen_calls` before/during tool execution).
3. Implement a deterministic `loop_guard` conditional edge checking: (a) no tool calls → `END`, (b) budget hit → `fallback`, (c) duplicate call → `fallback`, (d) otherwise → `tools`.
4. Add a `fallback` node producing a helpful partial `AIMessage` explaining *why* the loop stopped.
5. Keep an explicit `recursion_limit` on `graph.invoke(...)` and catch `GraphRecursionError` at the API boundary as a last resort.

---

## 10. Practical Examples

See [code/01_agent_loops.py](./code/01_agent_loops.py). It demonstrates all three termination paths offline:
1. **Budget exhaustion:** A fake model requesting distinct calls indefinitely stops cleanly via `fallback` when `max_iterations=3`.
2. **Duplicate/cycle detection:** A fake model repeating `search_kb(query="timeout")` stops immediately on the repeated fingerprint.
3. **Hard `recursion_limit` safety net:** An unguarded cyclic graph deliberately hits `recursion_limit=4` and catches `GraphRecursionError`.

---

## 11. Expected Output

*(Illustrative output — `langgraph` is not preinstalled in the audit environment; run locally with `langgraph>=1.0.0` and `langchain-core>=1.0.0` to reproduce.)*

```text
=== 1. Soft Budget Exit (max_iterations=3) ===
Stop reason: max_iterations_reached
Iterations: 3 | Final: Stopped safely (max_iterations_reached) after 3 iterations.

=== 2. Duplicate Call / Cycle Exit ===
Stop reason: duplicate_tool_call
Iterations: 2 | Final: Stopped safely (duplicate_tool_call) after 2 iterations.

=== 3. Hard Runtime Safety Net (GraphRecursionError) ===
Caught GraphRecursionError as expected: Recursion limit of 4 reached without hitting a stop condition.

All assertions passed.
```

---

## 12. Real-World Applications

- **Customer-Facing Copilots:** Enforcing strict latency/cost SLAs (e.g., max 4 tool calls per message).
- **Autonomous Coding Agents:** Stopping edit-test-fail thrashing when the exact same test error repeats 3 times.
- **Deep Research Pipelines:** Gracefully synthesizing findings collected so far when step or token budgets expire.
- **Enterprise Billing Safeguards:** Per-tier `max_iterations` and `ToolCallLimitMiddleware` limits.

---

## 13. Advantages & Limitations

**Advantages**
- Eliminates surprise runaway token bills.
- Produces clean, user-friendly partial answers instead of stack traces.
- Early cycle detection saves wasted LLM + tool calls immediately.

**Limitations**
- Overly aggressive limits can cut off legitimate deep reasoning tasks.
- Duplicate-call blocking must be careful with **polling** tools (e.g., `check_job_status(id=42)` genuinely needs repeated identical calls!).

---

## 14. Common Mistakes & Troubleshooting

1. **Relying solely on `recursion_limit` for normal flow control:** Users see crashes instead of partial summaries. Always pair with soft budgets.
2. **Blocking legitimate polling calls:** Exempt idempotent status-check tools (or allow `N` retries before triggering cycle guard).
3. **Forgetting `sort_keys=True` when fingerprinting args:** Dict key ordering differences bypass naive string comparisons.
4. **Setting `recursion_limit` too low for multi-hop graphs:** Remember a 5-hop ReAct loop uses ~11 supersteps — plus extra nodes.
5. **Unbounded outer retries around a looping agent:** Retrying a timed-out/looping agent 3× multiplies the cost by 3×!

---

## 15. Best Practices

- Layer **all four** stop mechanisms: completion → cycle guard → soft budget → hard `recursion_limit`.
- Emit structured telemetry (`stop_reason`, `iterations`, `tool_calls`) on every run so you can alert when `fallback` rates spike.
- Allow a **final wrap-up turn** when 1 step remains (using `RemainingSteps` or `iterations == max_iterations`) so the model summarizes what it already gathered.
- Distinguish transient retries (with a small cap) from genuine no-progress loops.

---

## 16. Comparison with Related Concepts

| Mechanism | Crashes Graph? | Catches Thrashing? | Gives Partial Answer? |
| :--- | :---: | :---: | :---: |
| **`recursion_limit`** | Yes (`GraphRecursionError`) | Only after N steps | No (unless caught) |
| **Soft `max_iterations`** | No | After budget | Yes (`fallback` node) |
| **Duplicate / Cycle Guard** | No | Immediately | Yes (`fallback` node) |
| **`ModelCallLimitMiddleware` / `ToolCallLimitMiddleware`** | Configurable | Call count | Yes (when configured) |

---

## 17. Key Takeaways

1. Never ship a cyclic agent without **both** a soft graceful budget and a hard `recursion_limit`.
2. Canonicalize tool arguments (`sort_keys=True`) to catch duplicate-call cycles reliably.
3. Log `stop_reason` on every invocation — rising `max_iterations_reached` rates signal broken tools or unclear prompts.
4. In LangChain 1.x `create_agent`, use `ModelCallLimitMiddleware` and `ToolCallLimitMiddleware` out of the box.

---

## 18. Interview Questions & Answers

**Q1: How many supersteps does a ReAct agent with 4 tool-call rounds take?**
**A:** Roughly `2 * 4 + 1 = 9` supersteps (4 `agent` calls + 4 `tools` executions + 1 final `agent` call). With `recursion_limit=8`, it would raise `GraphRecursionError` right before producing the final answer.

**Q2: What is the difference between `recursion_limit` and a soft iteration budget in state?**
**A:** `recursion_limit` is a runtime circuit breaker that aborts execution with `GraphRecursionError`. A soft budget checks a state counter in a conditional edge and routes to a `fallback` node so the user receives a clean, partial explanation.

**Q3: When can naive duplicate tool-call detection cause a bug?**
**A:** On legitimate **polling** tools (e.g., `check_build_status(job_id=7)`) or flaky APIs that succeed on a second attempt. Allowlist polling tools or trigger the guard only after `k` repeated identical calls / zero state change.

**Q4: How can an agent "know" it is running out of steps so it wraps up gracefully?**
**A:** Use LangGraph's `RemainingSteps` managed channel or check `state["iterations"] == state["max_iterations"] - 1`, and inject a short instruction telling the model to stop calling tools and summarize what it has so far.

**Q5: What metric should you monitor in production to catch silent loop regressions?**
**A:** Track the distribution of `stop_reason` (normal completion vs. `max_iterations_reached` vs. `duplicate_tool_call` vs. `GraphRecursionError`), p95 iteration count, and tokens per request.

---

## 19. Official Documentation & References

- [LangGraph Graph API (`recursion_limit`, `StateGraph`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain Agents (`create_agent`, Call-Limit Middleware)](https://docs.langchain.com/oss/python/langchain/agents)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

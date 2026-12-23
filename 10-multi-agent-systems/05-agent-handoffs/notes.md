# 🔁 Agent Handoffs in LangGraph

> **Module:** `10 — Multi-Agent Systems` | **Lesson:** `05 — Agent Handoffs`  
> **Runtime Target:** `langgraph >= 1.0.0`, `langchain >= 1.0.0`, `python >= 3.11`  
> **Repository Path:** `10-multi-agent-systems/05-agent-handoffs/notes.md`

---

## 1. Introduction

While **topologies** (Supervisor, Hierarchical, Network) describe *who connects to whom*, **Agent Handoffs** define the exact **runtime mechanism** for transferring execution, ownership, and context from Agent A to Agent B cleanly.

Poorly designed handoffs cause the classic multi-agent bugs: **dangling `tool_call` IDs** (causing OpenAI/Anthropic 400 errors), **lost context** (making the user repeat themselves), **infinite handoff bounces**, and **corrupted active-agent pointers**.

---

## 2. What Is an Agent Handoff?

An **Agent Handoff** is an **atomic transition** in which the currently active agent yields control to another specialist agent while transferring:

1. **Control Flow:** Which node executes next (`goto="target_agent"`, optionally `graph=Command.PARENT`).
2. **Ownership:** Updating `active_agent` / `handoff_stack` so the receiving agent knows it owns the turn (and optionally who to return to).
3. **Context Payload:** A distilled, structured summary — or sanitized message slice — explaining what was already tried and what remains.
4. **Protocol Integrity:** Ensuring any LLM tool-calling message pair (`AIMessage(tool_calls=[...])` ↔ `ToolMessage(tool_call_id=...)`) stays valid when entering the target agent!

---

## 3. Why It Is Important

- **Eliminates LLM Provider Protocol Errors:** When a tool triggers a handoff inside a ReAct loop, skipping the paired `ToolMessage` causes immediate API errors (`tool_call_id did not have response messages`).
- **Prevents Repeated Questions:** Structured handoff context tells the receiving agent *what the user already gave* (order ID, verified email, error code).
- **Supports Return-to-Caller Semantics:** Using a small `return_stack`, Agent B can temporarily handle a subtask and hand control cleanly *back* to Agent A.
- **Makes Routing Auditable & Safe:** Explicit handoff records (`from_agent`, `to_agent`, `reason`, `timestamp/step`) enable tracing, rate-limiting, and ping-pong prevention.

---

## 4. Core Concepts & Terminology

| Term | Meaning | LangGraph Primitive |
| :--- | :--- | :--- |
| **Handoff Command** | Atomic state update + node transition | `Command(update={...}, goto="target")` |
| **Handoff Tool** | `@tool` returning a `Command` (using `InjectedToolCallId`) to transfer from inside a ReAct agent | `return Command(update={"messages": [ToolMessage(..., tool_call_id=tool_call_id)], ...}, goto=target, graph=Command.PARENT)` |
| **Handoff Payload / Context** | Minimal structured briefing attached to the transfer | `HandoffRecord(TypedDict)` |
| **Return Stack** | Stack of caller agent names enabling call-and-return handoffs | `return_stack: list[str]` |
| **Message Hygiene** | Keeping `AIMessage(tool_calls)` paired with matching `ToolMessage` IDs | `ToolMessage(content=..., tool_call_id=...)` |
| **Warm vs. Cold Handoff** | **Warm:** passes distilled summary + open facts; **Cold:** transfers raw request only | Choice of payload passed in `update` |
| **Handoff Budget** | Hard cap preventing unbounded handoff chains | `handoff_count` / `max_handoffs` |

---

## 5. How It Works Internally

Consider two common handoff implementations in LangGraph `>= 1.0.0`:

### Pattern A: Node-Level `Command` Handoff
A graph node (router or specialist) finishes its step and returns `Command(update={"handoffs": [record], "active_agent": "target"}, goto="target")`. LangGraph commits `update` via the state's reducers **atomically** and schedules `"target"` in the very next superstep.

### Pattern B: Tool-Triggered Handoff Inside a Subagent (`InjectedToolCallId`)
When an LLM agent created via `create_agent` calls a tool named `transfer_to_refunds(reason)`:
1. The LLM emits an `AIMessage` containing `tool_calls=[{"id": "call_123", "name": "transfer_to_refunds", "args": {...}}]`.
2. Inside the tool function, `tool_call_id: Annotated[str, InjectedToolCallId]` receives `"call_123"`.
3. The tool returns `Command(update={"messages": [ToolMessage(content="Transferred to refunds.", tool_call_id="call_123")], "active_agent": "refunds"}, goto="refunds", graph=Command.PARENT)`.
4. Because the `ToolMessage` closes the open `tool_call_id`, the **next agent's LLM call sees a 100% valid conversation transcript**!

---

## 6. Architecture & Execution Flow

```mermaid
sequenceDiagram
    participant U as User
    participant A as Intake Agent
    participant G as Guard / Protocol Layer
    participant B as Specialist Agent (Billing)
    participant C as Specialist Agent (Escalation)

    U->>A: "Double charged & need urgent refund"
    A->>G: HandoffRequest(to="billing", reason="duplicate charge", summary="...")
    G->>G: Check max_handoffs + valid target + push return_stack
    G->>B: Command(update=context + ToolMessage, goto="billing")
    B->>B: Verify duplicate charge ($49.00)
    B->>G: HandoffRequest(to="escalation", reason="policy override > $25")
    G->>C: Command(update=context, goto="escalation")
    C->>U: Approved $49 refund + confirmation ID
```

---

## 7. Important APIs, Classes, Methods & Parameters

| API / Import | Role in Agent Handoffs |
| :--- | :--- |
| `from langgraph.types import Command` | Primary handoff primitive (`update`, `goto`, `graph=Command.PARENT`). |
| `from langchain_core.tools import InjectedToolCallId, tool` | Injects exact `tool_call_id` so handoff tools emit a valid closing `ToolMessage`. |
| `from langchain_core.messages import ToolMessage` | Closes the originating `AIMessage.tool_calls` entry during tool-triggered handoffs. |
| `from langgraph.prebuilt import InjectedState` | (Optional) Lets a handoff tool inspect current state read-only without exposing fields to LLM args. |
| `from langchain.agents import create_agent` | Current (`>= 1.0.0`) agent factory replacing deprecated `langgraph.prebuilt.create_react_agent`. |
| `Command[Literal["intake", "billing", "escalation", "__end__"]]` | Documents legal handoff targets for graph validation and rendering. |

---

## 8. Syntax & Code Explanations

### 8.1 Factory Function for Clean Handoff Tools (LLM Subagents)

```python
from typing import Annotated
from langchain_core.messages import ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langgraph.types import Command

def make_handoff_tool(target_agent: str, description: str):
    """Create a protocol-safe handoff tool that closes tool_call_id cleanly."""
    @tool(f"transfer_to_{target_agent}", description=description)
    def handoff(
        reason: str,
        summary: str,
        tool_call_id: Annotated[str, InjectedToolCallId],
    ) -> Command:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=f"Handed off to {target_agent}: {reason} | Context: {summary}",
                        tool_call_id=tool_call_id,
                    )
                ],
                "active_agent": target_agent,
                "handoff_reason": reason,
            },
            goto=target_agent,
            graph=Command.PARENT,
        )
    return handoff
```

### 8.2 Call-and-Return Handoff via `return_stack`

```python
# When Agent A needs temporary verification from Agent B and wants control back:
stack = [*state["return_stack"], "agent_a"]  # Immutable push (never mutate in place!)

# When Agent B finishes:
if state["return_stack"]:
    caller = state["return_stack"][-1]
    remaining = state["return_stack"][:-1]
    return Command(
        update={"return_stack": remaining, "active_agent": caller},
        goto=caller,
    )
```

---

## 9. Step-by-Step Implementation

1. **Define a `HandoffRecord` schema** (`from_agent`, `to_agent`, `reason`, `summary`, `step`).
2. **Choose warm vs. cold handoff policy** — default to **warm handoffs** with concise structured summaries rather than dumping full scratchpads.
3. **Add protocol hygiene** — when handing off from a tool call, always append a matching `ToolMessage(tool_call_id=...)`.
4. **Add a `handoff_count` / `max_handoffs` budget** and an explicit `escalation` / `fallback` node.
5. **Optionally implement `return_stack`** when one specialist must delegate a verification check and resume control afterward.
6. **Log every handoff** to an `Annotated[list[HandoffRecord], operator.add]` audit field for traceability.

---

## 10. Practical Examples

See [code/01_agent_handoffs.py](./code/01_agent_handoffs.py) for a complete runnable offline implementation showcasing:
- **Warm handoff chain:** `intake` → `billing` → `policy_verifier` (call-and-return via `return_stack`!) → `billing` → `END`.
- **Protocol-safe `ToolMessage` hygiene** check confirming every `tool_call_id` has a matching response entry.
- **Handoff budget guard** halting excessive transfers safely at `max_handoffs`.

---

## 11. Expected Output

Running `python 10-multi-agent-systems/05-agent-handoffs/code/01_agent_handoffs.py` with `langgraph >= 1.0.0` installed produces output similar to the following *(illustrative — `langgraph` is not preinstalled in this audit environment)*:

```text
=== Agent Handoffs Demo (Offline) ===
Handoff trace: intake->billing -> billing->policy_verifier(push) -> policy_verifier->billing(pop) -> billing:resolved
Handoff audit records: 3
Unmatched tool_call_ids: []
Final answer: Issued $49.00 duplicate-charge refund after policy verification (approved).

Budget-cap demo trace: intake->billing -> billing:handoff_cap->fallback
All assertions passed.
```

---

## 12. Real-World Applications

- **Tiered Technical Support:** Intake bot warmly hands verified diagnostics to Billing, Security, or SRE — and resumes intake if needed.
- **Banking & KYC Verification:** Loan Advisor hands off temporarily to an Identity Verifier (`return_stack` push), then regains control once KYC passes.
- **Healthcare Triage:** Symptom Collector hands structured vitals/history to Specialist Scheduling or Nurse Escalation without forcing patients to repeat details.
- **E-Commerce Order Ops:** Order Status agent hands off cleanly to Returns or Carrier Claims with order ID and defect summary attached.

---

## 13. Advantages & Limitations

| Advantages | Limitations |
| :--- | :--- |
| Seamless, zero-repetition user experience (warm handoffs) | Easy to break LLM API invariants if `ToolMessage` pairing is missed |
| Atomic state + routing prevents partial/inconsistent transitions | Call-and-return stacks add state complexity if poorly bounded |
| Clear audit trail (`HandoffRecord` list) | Passing oversized message histories during handoffs causes token bloat |

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom | Fix |
| :--- | :--- | :--- |
| **Missing `ToolMessage` on tool-triggered handoff** | Provider 400 error: `An assistant message with 'tool_calls' must be followed by tool messages` | Inject `InjectedToolCallId` and emit a closing `ToolMessage` inside `Command.update["messages"]`. |
| **Cold handoffs dropping user context** | Receiving specialist re-asks for order ID or issue summary | Always include a structured `summary` / `verified_facts` payload. |
| **Mutating `state["return_stack"].pop()` in place** | Corrupted checkpoints and non-deterministic replays | Copy immutably: `state["return_stack"][:-1]`. |
| **Unbounded handoff chains** | Latency spike or `GraphRecursionError` | Enforce `max_handoffs` and route to a `fallback` terminator. |
| **Forgetting `graph=Command.PARENT` inside a subgraph handoff tool** | `Command(goto="billing")` tries to find `"billing"` inside the child graph and fails | Pass `graph=Command.PARENT` when targeting a sibling node in the parent graph. |

---

## 15. Best Practices

1. **Wrap handoff creation in a reusable helper** so every agent records `HandoffRecord`, checks `max_handoffs`, and updates `active_agent` identically.
2. **Keep `summary` concise** (1–3 sentences + structured IDs) — never dump entire raw logs into the handoff payload.
3. **Validate `tool_call_id` hygiene** in unit tests whenever mixing tool-calling agents and handoffs.
4. **Use `return_stack` sparingly** (max depth 1–2); if you need complex multi-step nesting, prefer a Supervisor or Hierarchical Subgraph.
5. **Write explicit handoff criteria in prompts** (*"Transfer to `billing` ONLY for charges, invoices, or refunds"*).

---

## 16. Comparison with Related Concepts

| Concept | Focus | Key Primitive |
| :--- | :--- | :--- |
| **Agent Handoffs (`05`)** | *Mechanism* of safe state + control transfer | `Command`, `InjectedToolCallId`, `ToolMessage`, `return_stack` |
| **Network of Agents (`04`)** | *Topology* of peer-to-peer routing | Peer mesh + ping-pong guards |
| **Agent Communication (`06`)** | *Data format & scoping* of shared/private state | Message envelopes, filtering, schemas |
| **Supervisor Pattern (`02`)** | *Centralized control* delegating to workers | Hub-and-spoke router or subagent-as-tool |

---

## 17. Key Takeaways

- A great handoff transfers **control, ownership, context, and valid message protocol** atomically via `Command`.
- Tool-triggered handoffs **must** emit a closing `ToolMessage` using `InjectedToolCallId` to keep LLM chat histories valid.
- **Warm handoffs** with structured `HandoffRecord` summaries prevent users from repeating themselves while avoiding context bloat.
- Immutable `return_stack` enables temporary **call-and-return** consultations between specialists.

---

## 18. Interview Questions & Answers

1. **Q: Why does a tool-triggered handoff inside a LangGraph ReAct agent fail with a 400 API error if you forget `ToolMessage`?**  
   **A:** LLM APIs require every `AIMessage` containing a `tool_call_id` to be immediately followed by a `ToolMessage` with the matching ID. Returning `Command(goto=next_agent)` without appending that `ToolMessage` leaves a dangling `tool_call_id` in the message history when the receiving agent calls the LLM.

2. **Q: What is the difference between a warm handoff and a cold handoff?**  
   **A:** A cold handoff transfers only control (and perhaps the raw user prompt), forcing the receiving agent to rediscover context. A warm handoff transfers a compact structured brief — verified facts, user intent, actions already taken, and reason for transfer — minimizing repetition and latency.

3. **Q: How do you implement temporary call-and-return handoffs without adding a central supervisor?**  
   **A:** Maintain an immutable `return_stack: list[str]` in state. When Agent A needs Agent B's check, it pushes `"agent_a"` onto the stack and routes to `"agent_b"`. When Agent B finishes, it pops `"agent_a"` immutably and routes back via `Command(goto="agent_a")`.

4. **Q: Why must you pass `graph=Command.PARENT` when a handoff tool runs inside a compiled subgraph?**  
   **A:** By default, `Command(goto="target")` resolves `"target"` inside the *current* graph scope. Inside a specialist subgraph, sibling agents live in the enclosing parent graph, so `graph=Command.PARENT` instructs LangGraph to bubble the transition up to the parent.

5. **Q: What belongs in a production `HandoffRecord` for observability?**  
   **A:** `from_agent`, `to_agent`, `reason`, concise `summary`, `step` / hop count, and optional `confidence` or `correlation_id`. This makes debugging unexpected routing paths and computing handoff-rate metrics straightforward.

---

## 19. Official Documentation & References

- [LangChain Multi-Agent Overview (Handoffs)](https://docs.langchain.com/oss/python/langchain/multi-agent)
- [LangGraph Graph API (`Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

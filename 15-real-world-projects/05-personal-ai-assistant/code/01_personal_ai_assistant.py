"""Offline-runnable Personal AI Assistant capstone using LangGraph >= 1.0.0.

Demonstrates:
- Dual memory model: ``InMemorySaver`` (thread checkpoints/HITL) + ``InMemoryStore``
  (cross-session semantic preferences & episodic logs).
- Trusted user scoping via ``context_schema`` and ``Runtime``.
- Mock MCP-style tool adapters (calendar, reminders, preferences).
- Human-in-the-loop ``interrupt()`` confirmation before destructive actions.

No API keys or network access required.
Run:
    pip install "langgraph>=1.0.0"
    python 15-real-world-projects/05-personal-ai-assistant/code/01_personal_ai_assistant.py
"""

from __future__ import annotations

import operator
import re
from dataclasses import dataclass
from typing import Annotated, Any, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command, interrupt


@dataclass(frozen=True)
class AssistantContext:
    user_id: str
    timezone: str = "UTC"


class AssistantState(TypedDict):
    message: str
    loaded_preferences: dict[str, str]
    recent_episodes: list[str]
    intent: Literal["save_preference", "recall_schedule", "add_reminder", "cancel_event", "general_qa"]
    target_id: str
    payload_value: str
    confirmed: bool
    tool_result: dict[str, Any]
    response: str
    audit_log: Annotated[list[str], operator.add]


# Mock MCP-style external server states (in-memory for offline execution).
CALENDAR_EVENTS: dict[str, dict[str, str]] = {
    "EVT-1": {"title": "Design Review", "time": "10:00", "status": "scheduled"},
    "EVT-2": {"title": "Sprint Retro", "time": "15:00", "status": "scheduled"},
}
REMINDERS: list[str] = []

EVENT_ID_RE = re.compile(r"\b(EVT-\d+)\b", re.IGNORECASE)
HOURS_RE = re.compile(r"\b(\d{2}:\d{2}-\d{2}:\d{2})\b")


def load_memory(state: AssistantState, runtime: Runtime[AssistantContext]) -> dict[str, Any]:
    """Load user-scoped semantic preferences and episodic logs from Store."""
    assert runtime.store is not None, "Graph must be compiled with a store."
    uid = runtime.context.user_id
    pref_items = runtime.store.search(("users", uid, "preferences"))
    prefs = {item.key: str(item.value.get("value", "")) for item in pref_items}

    ep_items = runtime.store.search(("users", uid, "episodes"))
    episodes = [str(item.value.get("summary", "")) for item in ep_items][-5:]

    return {
        "loaded_preferences": prefs,
        "recent_episodes": episodes,
        "audit_log": [f"load_memory: user={uid} prefs={len(prefs)} episodes={len(episodes)}"],
    }


def route_request(
    state: AssistantState,
) -> Command[Literal["execute_safe_tool", "confirm_action", "record_and_respond"]]:
    """Classify request and route destructive actions behind interrupt()."""
    msg = state["message"].lower()
    evt_match = EVENT_ID_RE.search(state["message"])
    hrs_match = HOURS_RE.search(state["message"])

    if "focus hours" in msg and hrs_match:
        return Command(
            goto="execute_safe_tool",
            update={
                "intent": "save_preference",
                "target_id": "focus_hours",
                "payload_value": hrs_match.group(1),
                "audit_log": ["route_request -> save_preference"],
            },
        )
    if "cancel" in msg and evt_match:
        return Command(
            goto="confirm_action",
            update={
                "intent": "cancel_event",
                "target_id": evt_match.group(1).upper(),
                "audit_log": ["route_request -> confirm_action (destructive)"],
            },
        )
    if "remind" in msg:
        return Command(
            goto="execute_safe_tool",
            update={
                "intent": "add_reminder",
                "target_id": "reminder",
                "payload_value": state["message"],
                "audit_log": ["route_request -> add_reminder"],
            },
        )
    if any(k in msg for k in ("schedule", "calendar", "events", "meetings")):
        return Command(
            goto="execute_safe_tool",
            update={
                "intent": "recall_schedule",
                "target_id": "calendar",
                "audit_log": ["route_request -> recall_schedule"],
            },
        )
    return Command(
        goto="record_and_respond",
        update={
            "intent": "general_qa",
            "response": "I can save preferences, check your calendar, add reminders, or cancel events (with confirmation).",
            "audit_log": ["route_request -> general_qa"],
        },
    )


def execute_safe_tool(state: AssistantState, runtime: Runtime[AssistantContext]) -> dict[str, Any]:
    """Run read-only or reversible mock MCP tools."""
    assert runtime.store is not None
    uid = runtime.context.user_id
    intent = state["intent"]

    if intent == "save_preference":
        runtime.store.put(
            ("users", uid, "preferences"),
            state["target_id"],
            {"value": state["payload_value"]},
        )
        return {
            "tool_result": {"ok": True, "key": state["target_id"], "value": state["payload_value"]},
            "response": f"Saved preference: {state['target_id']}={state['payload_value']}.",
            "audit_log": [f"execute_safe_tool: saved {state['target_id']}"],
        }

    if intent == "add_reminder":
        REMINDERS.append(state["payload_value"])
        return {
            "tool_result": {"ok": True, "count": len(REMINDERS)},
            "response": f"Reminder added ({len(REMINDERS)} total).",
            "audit_log": ["execute_safe_tool: added reminder"],
        }

    # recall_schedule (personalized with cross-session focus_hours preference)
    active = [
        f"{eid} ({meta['title']} {meta['time']})"
        for eid, meta in CALENDAR_EVENTS.items()
        if meta["status"] == "scheduled"
    ]
    focus = state["loaded_preferences"].get("focus_hours")
    note = f" Note: Protecting your focus hours ({focus})." if focus else ""
    return {
        "tool_result": {"ok": True, "events": active},
        "response": f"Your upcoming events: {', '.join(active)}.{note}",
        "audit_log": [f"execute_safe_tool: listed {len(active)} event(s)"],
    }


def confirm_action(
    state: AssistantState,
) -> Command[Literal["execute_destructive_tool", "record_and_respond"]]:
    """Pause for explicit user confirmation before cancelling a calendar event."""
    event_id = state["target_id"]
    event = CALENDAR_EVENTS.get(event_id, {"title": "Unknown Event", "time": "?"})
    decision = interrupt(
        {
            "action": "cancel_event",
            "event_id": event_id,
            "title": event["title"],
            "time": event["time"],
        }
    )
    if decision.get("approved") is True:
        return Command(
            goto="execute_destructive_tool",
            update={"confirmed": True, "audit_log": [f"confirm_action: approved {event_id}"]},
        )
    return Command(
        goto="record_and_respond",
        update={
            "confirmed": False,
            "response": f"Aborted cancellation of {event_id} ({event['title']}).",
            "audit_log": [f"confirm_action: rejected {event_id}"],
        },
    )


def execute_destructive_tool(state: AssistantState) -> dict[str, Any]:
    """Cancel the calendar event only after interrupt() returned approved=True."""
    event_id = state["target_id"]
    event = CALENDAR_EVENTS.get(event_id)
    if not event:
        return {
            "tool_result": {"ok": False, "error": "not_found"},
            "response": f"Event {event_id} does not exist.",
        }
    event["status"] = "cancelled"
    return {
        "tool_result": {"ok": True, "event_id": event_id, "status": "cancelled"},
        "response": f"Cancelled {event_id} ({event['title']}). Recorded in memory.",
        "audit_log": [f"execute_destructive_tool: cancelled {event_id}"],
    }


def record_and_respond(state: AssistantState, runtime: Runtime[AssistantContext]) -> dict[str, Any]:
    """Persist notable actions as episodic memories across sessions."""
    assert runtime.store is not None
    if state["intent"] in {"save_preference", "add_reminder", "cancel_event"} and state["tool_result"].get("ok"):
        uid = runtime.context.user_id
        existing = runtime.store.search(("users", uid, "episodes"))
        ep_key = f"ep-{len(existing) + 1:03d}"
        runtime.store.put(
            ("users", uid, "episodes"),
            ep_key,
            {"summary": f"{state['intent']}: {state['target_id']}"},
        )
        return {"audit_log": [f"record_and_respond: stored {ep_key}"]}
    return {"audit_log": ["record_and_respond: no episode written"]}


def build_assistant_graph() -> tuple[Any, InMemoryStore]:
    store = InMemoryStore()
    builder = StateGraph(AssistantState, context_schema=AssistantContext)
    builder.add_node("load_memory", load_memory)
    builder.add_node("route_request", route_request)
    builder.add_node("execute_safe_tool", execute_safe_tool)
    builder.add_node("confirm_action", confirm_action)
    builder.add_node("execute_destructive_tool", execute_destructive_tool)
    builder.add_node("record_and_respond", record_and_respond)

    builder.add_edge(START, "load_memory")
    builder.add_edge("load_memory", "route_request")
    builder.add_edge("execute_safe_tool", "record_and_respond")
    builder.add_edge("execute_destructive_tool", "record_and_respond")
    builder.add_edge("record_and_respond", END)

    graph = builder.compile(checkpointer=InMemorySaver(), store=store)
    return graph, store


def make_input(message: str) -> AssistantState:
    return {
        "message": message,
        "loaded_preferences": {},
        "recent_episodes": [],
        "intent": "general_qa",
        "target_id": "",
        "payload_value": "",
        "confirmed": False,
        "tool_result": {},
        "response": "",
        "audit_log": [],
    }


def main() -> None:
    graph, store = build_assistant_graph()
    ctx = AssistantContext(user_id="user-42", timezone="America/Los_Angeles")

    # Session 1 on thread-a: store long-term focus_hours preference.
    r1 = graph.invoke(
        make_input("Set my focus hours to 09:00-12:00"),
        config={"configurable": {"thread_id": "thread-a"}},
        context=ctx,
    )
    print(f"[Session 1 / thread-a] {r1['response']}")

    # Session 2 on BRAND-NEW thread-b: recalls preference saved in thread-a!
    r2 = graph.invoke(
        make_input("What is on my calendar today?"),
        config={"configurable": {"thread_id": "thread-b"}},
        context=ctx,
    )
    print(f"[Session 2 / thread-b] Schedule reply: {r2['response']}")
    assert "09:00-12:00" in r2["response"], "Expected cross-session preference recall"

    # Session 3 on thread-c: destructive cancellation pauses via interrupt().
    cfg3 = {"configurable": {"thread_id": "thread-c"}}
    paused = graph.invoke(make_input("Please cancel EVT-1"), config=cfg3, context=ctx)
    assert "__interrupt__" in paused, "Expected HITL confirmation interrupt"
    print(f"[Session 3 / thread-c] Interrupted payload: {paused['__interrupt__'][0].value}")
    assert CALENDAR_EVENTS["EVT-1"]["status"] == "scheduled", "Must NOT cancel before approval"

    r3 = graph.invoke(Command(resume={"approved": True}), config=cfg3, context=ctx)
    print(f"[Session 3 / thread-c] After confirmation: {r3['response']}")
    assert CALENDAR_EVENTS["EVT-1"]["status"] == "cancelled"

    episodes = store.search(("users", "user-42", "episodes"))
    print(f"Cross-session episodes stored: {len(episodes)}")
    assert len(episodes) == 2

    # Isolation check: another user must NOT see user-42's preferences.
    other_prefs = store.search(("users", "user-99", "preferences"))
    assert len(other_prefs) == 0, "Expected strict user namespace isolation"
    print("All assertions passed.")


if __name__ == "__main__":
    main()

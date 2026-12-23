"""Offline-runnable Travel Planning & Booking Agent using LangGraph >= 1.0.0.

Demonstrates:
- Cross-session traveler preferences loaded from ``InMemoryStore`` via ``Runtime``.
- Parallel provider search (flights, hotels, activities) via ``Send`` and ``operator.add``.
- Deterministic budget constraint solver with bounded re-plan/downgrade loop.
- Human-in-the-loop ``interrupt()`` booking confirmation with itemized pricing.
- Idempotent confirmation codes issued only *after* explicit approval.

No API keys or network access required.
Run:
    pip install "langgraph>=1.0.0"
    python 15-real-world-projects/09-travel-planning-agent/code/01_travel_planning_agent.py
"""

from __future__ import annotations

import hashlib
import operator
from dataclasses import dataclass
from typing import Annotated, Any, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command, Send, interrupt


@dataclass(frozen=True)
class TravelContext:
    traveler_id: str
    currency: str = "USD"


class TravelState(TypedDict):
    destination: str
    nights: int
    budget: float
    interests: list[str]
    preferences: dict[str, str]
    options: Annotated[list[dict[str, Any]], operator.add]
    tier_index: int
    replan_count: int
    max_replans: int
    selected_bundle: dict[str, Any]
    within_budget: bool
    itinerary: str
    booking_approved: bool
    confirmations: dict[str, Any]
    audit_log: Annotated[list[str], operator.add]


class ProviderTaskState(TypedDict):
    destination: str
    provider: Literal["flights", "hotels", "activities"]


# Mock multi-tier catalog (index 0 = preferred/comfort, index 1 = value/budget).
PROVIDER_CATALOG: dict[str, dict[str, list[dict[str, Any]]]] = {
    "Tokyo": {
        "flights": [
            {"id": "JL-001", "name": "Direct Business-Flex", "price": 900.0},
            {"id": "NH-204", "name": "Direct Economy", "price": 520.0},
        ],
        "hotels": [
            {"id": "HT-LUX", "name": "Shinjuku Grand", "price_per_night": 240.0},
            {"id": "HT-VAL", "name": "Shibuya Boutique Inn", "price_per_night": 140.0},
        ],
        "activities": [
            {"id": "AC-1", "name": "Tsukiji Food Tour", "tag": "food", "price": 60.0},
            {"id": "AC-2", "name": "TeamLab Museum", "tag": "art", "price": 40.0},
            {"id": "AC-3", "name": "Meiji Shrine Walk", "tag": "culture", "price": 0.0},
        ],
    }
}


def load_preferences(state: TravelState, runtime: Runtime[TravelContext]) -> dict[str, Any]:
    assert runtime.store is not None
    items = runtime.store.search(("travelers", runtime.context.traveler_id, "preferences"))
    prefs = {item.key: str(item.value.get("value", "")) for item in items}
    return {
        "preferences": prefs,
        "audit_log": [f"load_preferences: loaded {list(prefs.keys())}"],
    }


def dispatch_providers(state: TravelState) -> list[Send]:
    return [
        Send("search_provider", {"destination": state["destination"], "provider": p})
        for p in ("flights", "hotels", "activities")
    ]


def search_provider(state: ProviderTaskState) -> dict[str, Any]:
    dest = state["destination"]
    provider = state["provider"]
    entries = PROVIDER_CATALOG.get(dest, {}).get(provider, [])
    tagged = [{"provider": provider, **e} for e in entries]
    return {
        "options": tagged,
        "audit_log": [f"search_provider[{provider}]: {len(tagged)} option(s)"],
    }


def solve_constraints(
    state: TravelState,
) -> Command[Literal["solve_constraints", "draft_itinerary"]]:
    flights = [o for o in state["options"] if o["provider"] == "flights"]
    hotels = [o for o in state["options"] if o["provider"] == "hotels"]
    activities = [o for o in state["options"] if o["provider"] == "activities"]

    tier = min(state["tier_index"], len(flights) - 1, len(hotels) - 1)
    flight = flights[tier]
    hotel = hotels[tier]

    # Prefer activities matching traveler interests, capped at one main item per night (max 3).
    interest_set = {i.lower() for i in state["interests"]}
    preferred_acts = [a for a in activities if a["tag"] in interest_set]
    chosen_acts = (preferred_acts or activities)[: min(state["nights"], 3)]

    hotel_total = hotel["price_per_night"] * state["nights"]
    act_total = sum(a["price"] for a in chosen_acts)
    total_cost = round(flight["price"] + hotel_total + act_total, 2)

    bundle = {
        "flight": flight,
        "hotel": hotel,
        "nights": state["nights"],
        "activities": chosen_acts,
        "total_cost": total_cost,
    }

    if total_cost <= state["budget"]:
        return Command(
            goto="draft_itinerary",
            update={
                "selected_bundle": bundle,
                "within_budget": True,
                "audit_log": [f"solve_constraints (tier={tier}): total=${total_cost:.2f} fits budget=${state['budget']:.2f}"],
            },
        )

    max_tier = min(len(flights), len(hotels)) - 1
    if state["replan_count"] < state["max_replans"] and tier < max_tier:
        return Command(
            goto="solve_constraints",
            update={
                "selected_bundle": bundle,
                "tier_index": tier + 1,
                "replan_count": state["replan_count"] + 1,
                "audit_log": [f"solve_constraints (tier={tier}): total=${total_cost:.2f} > budget -> downgrade to tier={tier + 1}"],
            },
        )

    return Command(
        goto="draft_itinerary",
        update={
            "selected_bundle": bundle,
            "within_budget": False,
            "audit_log": [f"solve_constraints: over budget (${total_cost:.2f}), replans exhausted"],
        },
    )


def draft_itinerary(state: TravelState) -> dict[str, Any]:
    b = state["selected_bundle"]
    seat_pref = state["preferences"].get("seat_pref", "any")
    lines = [
        f"# {state['nights']}-Night Trip to {state['destination']}",
        f"- Flight: {b['flight']['name']} ({b['flight']['id']}) — ${b['flight']['price']:.2f} [seat pref: {seat_pref}]",
        f"- Hotel: {b['hotel']['name']} ({b['nights']} nights) — ${b['hotel']['price_per_night'] * b['nights']:.2f}",
        "## Planned Activities",
    ]
    for day, act in enumerate(b["activities"], start=1):
        lines.append(f"- Day {day}: {act['name']} (${act['price']:.2f})")
    lines.append(f"**Total: ${b['total_cost']:.2f}** (Budget: ${state['budget']:.2f} | Within budget: {state['within_budget']})")
    return {"itinerary": "\n".join(lines), "audit_log": ["draft_itinerary: completed"]}


def confirm_booking(
    state: TravelState,
) -> Command[Literal["execute_booking"] | str]:
    b = state["selected_bundle"]
    decision = interrupt(
        {
            "destination": state["destination"],
            "total_cost": b["total_cost"],
            "budget": state["budget"],
            "within_budget": state["within_budget"],
            "flight": b["flight"]["id"],
            "hotel": b["hotel"]["id"],
        }
    )
    if decision.get("approved") is True:
        return Command(
            goto="execute_booking",
            update={"booking_approved": True, "audit_log": ["confirm_booking: approved"]},
        )
    return Command(
        goto=END,
        update={"booking_approved": False, "audit_log": ["confirm_booking: declined by user"]},
    )


def _idem_code(prefix: str, seed: str) -> str:
    return f"{prefix}-{hashlib.sha256(seed.encode('utf-8')).hexdigest()[:6].upper()}"


def execute_booking(state: TravelState, runtime: Runtime[TravelContext]) -> dict[str, Any]:
    """Generate deterministic idempotent reservation codes only after approval."""
    b = state["selected_bundle"]
    base = f"{runtime.context.traveler_id}:{state['destination']}"
    confirmations = {
        "flight": _idem_code("FLT", f"{base}:{b['flight']['id']}"),
        "hotel": _idem_code("HTL", f"{base}:{b['hotel']['id']}"),
        "activities": [_idem_code("ACT", f"{base}:{a['id']}") for a in b["activities"]],
    }
    return {
        "confirmations": confirmations,
        "audit_log": [f"execute_booking: confirmed {confirmations}"],
    }


def build_travel_graph() -> tuple[Any, InMemoryStore]:
    store = InMemoryStore()
    builder = StateGraph(TravelState, context_schema=TravelContext)
    builder.add_node("load_preferences", load_preferences)
    builder.add_node("search_provider", search_provider)
    builder.add_node("solve_constraints", solve_constraints)
    builder.add_node("draft_itinerary", draft_itinerary)
    builder.add_node("confirm_booking", confirm_booking)
    builder.add_node("execute_booking", execute_booking)

    builder.add_edge(START, "load_preferences")
    builder.add_conditional_edges("load_preferences", dispatch_providers, ["search_provider"])
    builder.add_edge("search_provider", "solve_constraints")
    builder.add_edge("draft_itinerary", "confirm_booking")
    builder.add_edge("execute_booking", END)

    graph = builder.compile(checkpointer=InMemorySaver(), store=store)
    return graph, store


def main() -> None:
    graph, store = build_travel_graph()
    ctx = TravelContext(traveler_id="trav-7", currency="USD")
    store.put(("travelers", "trav-7", "preferences"), "seat_pref", {"value": "window"})

    cfg = {"configurable": {"thread_id": "trip-tokyo-001"}}
    initial: TravelState = {
        "destination": "Tokyo",
        "nights": 3,
        "budget": 1200.0,
        "interests": ["food", "art"],
        "preferences": {},
        "options": [],
        "tier_index": 0,
        "replan_count": 0,
        "max_replans": 2,
        "selected_bundle": {},
        "within_budget": False,
        "itinerary": "",
        "booking_approved": False,
        "confirmations": {},
        "audit_log": [],
    }

    paused = graph.invoke(initial, config=cfg, context=ctx)
    assert "__interrupt__" in paused, "Expected booking confirmation interrupt"
    quote = paused["__interrupt__"][0].value
    print(f"[Travel Plan] Replans={paused['replan_count']} | Total=${quote['total_cost']:.2f} (budget=$1200.00, within_budget={quote['within_budget']})")
    print(f"[HITL Quote] {quote}")
    assert paused["replan_count"] == 1, "Expected automatic downgrade from tier 0 to tier 1"
    assert quote["within_budget"] is True
    assert quote["total_cost"] == 1040.0  # 520 + (140*3) + 60 + 40
    assert "seat pref: window" in paused["itinerary"]
    assert paused["confirmations"] == {}, "Must NOT book prior to approval"

    booked = graph.invoke(Command(resume={"approved": True}), config=cfg, context=ctx)
    print(f"[Booked] confirmations={booked['confirmations']}")
    assert booked["booking_approved"] is True
    assert booked["confirmations"]["flight"].startswith("FLT-")
    assert booked["confirmations"]["hotel"].startswith("HTL-")
    assert len(booked["confirmations"]["activities"]) == 2
    print("All assertions passed.")


if __name__ == "__main__":
    main()

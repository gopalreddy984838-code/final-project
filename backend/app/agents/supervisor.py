import json
from app.agents.common import generate
from app.guardrails.input_guardrail import validate_travel_request
from app.schemas.travel import PlanRequest

AGENTS = ["flight_agent", "hotel_agent", "weather_agent", "budget_agent", "itinerary_agent"]

def supervisor_agent(state: dict) -> dict:
    query = state["user_query"]
    guard = validate_travel_request(query)
    if not guard.allowed:
        return {"blocked": True, "supervisor_reasoning": guard.reason, "final_response": guard.reason, "selected_agents": []}
    prompt = f"Choose needed agents from {AGENTS}. Always include itinerary_agent. Extract destination, origin, duration, budget, travel_style and special_preferences. Return JSON only with keys selected_agents, trip_constraints, reasoning. Request: {query}"
    raw = generate("You are a travel supervisor. Return valid JSON only.", prompt)
    try:
        parsed = json.loads(raw[raw.find("{"):raw.rfind("}")+1])
        selected = [name for name in parsed.get("selected_agents", []) if name in AGENTS]
        if "itinerary_agent" not in selected: selected.append("itinerary_agent")
        return {"blocked": False, "selected_agents": selected, "trip_constraints": parsed.get("trip_constraints", {}), "supervisor_reasoning": str(parsed.get("reasoning", ""))}
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Supervisor returned invalid routing JSON") from exc

AGENT_ORDER = ["flight_agent", "hotel_agent", "weather_agent", "budget_agent", "itinerary_agent"]

def selected_agents(state: dict) -> list[str]:
    requested = state.get("selected_agents") or []
    return [agent for agent in AGENT_ORDER if agent in requested]

def route_from_supervisor(state: dict) -> str:
    if state.get("blocked"): return "blocked"
    selected = selected_agents(state)
    return selected[0] if selected else "itinerary_agent"

def route_after_agent(current: str):
    def route(state: dict) -> str:
        ordered = selected_agents(state)
        try: index = AGENT_ORDER.index(current)
        except ValueError: return "itinerary_agent"
        return next((name for name in AGENT_ORDER[index+1:] if name in ordered), "itinerary_agent")
    return route

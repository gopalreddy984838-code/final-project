from app.graph.routing import selected_agents, route_from_supervisor, route_after_agent

def test_selected_agents_follow_canonical_order():
    assert selected_agents({"selected_agents":["weather_agent","flight_agent"]}) == ["flight_agent","weather_agent"]

def test_supervisor_routes_blocked_request(): assert route_from_supervisor({"blocked":True}) == "blocked"

def test_supervisor_defaults_to_itinerary(): assert route_from_supervisor({"selected_agents":[]}) == "itinerary_agent"

def test_route_skips_unselected_agents():
    route = route_after_agent("flight_agent")
    assert route({"selected_agents":["flight_agent","weather_agent","itinerary_agent"]}) == "weather_agent"

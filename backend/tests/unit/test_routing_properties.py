import pytest
from app.graph.routing import AGENT_ORDER, selected_agents, route_from_supervisor, route_after_agent

@pytest.mark.unit
def test_unknown_agents_are_ignored():
    assert selected_agents({"selected_agents":["made_up_agent","weather_agent"]}) == ["weather_agent"]

@pytest.mark.unit
def test_duplicate_agents_do_not_duplicate_routes():
    assert selected_agents({"selected_agents":["flight_agent","flight_agent"]}) == ["flight_agent"]

@pytest.mark.unit
@pytest.mark.parametrize("selected,expected", [
    ([], "itinerary_agent"),
    (["weather_agent"], "weather_agent"),
    (["budget_agent","flight_agent"], "flight_agent"),
    (["itinerary_agent"], "itinerary_agent"),
])
def test_supervisor_route_contract(selected, expected):
    assert route_from_supervisor({"selected_agents":selected}) == expected

@pytest.mark.unit
@pytest.mark.parametrize("current", AGENT_ORDER[:-1])
def test_route_after_agent_never_routes_backwards(current):
    route = route_after_agent(current)
    current_index = AGENT_ORDER.index(current)
    selected = AGENT_ORDER
    assert AGENT_ORDER.index(route({"selected_agents":selected})) > current_index

@pytest.mark.unit
def test_unknown_current_node_falls_back_to_itinerary():
    assert route_after_agent("unknown")({"selected_agents":["flight_agent"]}) == "itinerary_agent"

@pytest.mark.unit
def test_blocked_route_has_priority():
    assert route_from_supervisor({"blocked":True,"selected_agents":["flight_agent"]}) == "blocked"

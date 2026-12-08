from unittest.mock import patch
from app.agents.supervisor import supervisor_agent

def test_supervisor_blocks_non_travel_without_llm():
    result = supervisor_agent({"user_query":"Teach me calculus"})
    assert result["blocked"] is True

def test_supervisor_parses_routing_json():
    response = '{"selected_agents":["weather_agent"],"trip_constraints":{"destination":"Tokyo"},"reasoning":"Weather requested"}'
    with patch("app.agents.supervisor.generate", return_value=response):
        result = supervisor_agent({"user_query":"Plan a trip to Tokyo and discuss weather"})
    assert "itinerary_agent" in result["selected_agents"]
    assert result["trip_constraints"]["destination"] == "Tokyo"

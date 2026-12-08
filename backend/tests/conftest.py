import sys
from pathlib import Path
from unittest.mock import Mock
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as test_client:
        yield test_client

@pytest.fixture
def mock_completion():
    return Mock(return_value="A practical travel plan.")

@pytest.fixture
def sample_travel_state():
    return {
        "user_id": "test-user",
        "user_query": "Plan a 5-day trip to Tokyo with a moderate budget",
        "trip_constraints": {"destination": "Tokyo", "duration_days": 5},
        "selected_agents": ["flight_agent", "hotel_agent", "weather_agent", "budget_agent", "itinerary_agent"],
        "flight_results": "No live flight inventory available.",
        "hotel_results": "No live hotel inventory available.",
        "weather_results": "Weather data unavailable.",
        "budget_results": "Estimate only; verify costs.",
        "itinerary": "",
        "final_response": "",
    }

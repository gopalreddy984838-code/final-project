from app.agents.common import generate
from app.services.travel_data import airport_lookup, airline_lookup


def flight_agent(state: dict) -> dict:
    import asyncio
    destination = state.get("trip_constraints", {}).get("destination", "")
    airports, airlines = asyncio.run(airport_lookup(destination)), asyncio.run(airline_lookup())
    result = generate("You are a careful flight planning specialist. Never invent live fares or availability.", f"Give flight-planning guidance for: {state['user_query']}\nAirport data: {airports}\nAirline data: {airlines}. Distinguish verified data from general advice.")
    return {"flight_results": result}

import asyncio
from app.agents.common import generate
from app.services.travel_data import weather_lookup

def weather_agent(state: dict) -> dict:
    city = state.get("trip_constraints", {}).get("destination", "")
    data = asyncio.run(weather_lookup(city)) if city else {"message":"Destination not provided"}
    result = generate("You are a travel weather specialist. Explain dates matter; do not imply current weather is a future forecast.", f"Destination: {city}\nWeather tool data: {data}\nUser request: {state['user_query']}")
    return {"weather_results": result}

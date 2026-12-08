from app.agents.common import generate

def budget_agent(state: dict) -> dict:
    prompt = f"Assess the trip budget. Request: {state['user_query']}\nConstraints: {state.get('trip_constraints')}\nFlights: {state.get('flight_results')}\nHotels: {state.get('hotel_results')}\nWeather: {state.get('weather_results')}\nSeparate sourced prices from estimates. Include cost categories, risks, savings and feasibility."
    return {"budget_results": generate("You are a practical travel budget analyst. Never fabricate exact prices.", prompt)}

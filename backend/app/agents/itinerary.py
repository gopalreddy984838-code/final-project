from app.agents.common import generate

def itinerary_agent(state: dict) -> dict:
    prompt = f"Create a practical draft itinerary for human review. Request: {state['user_query']}\nConstraints: {state.get('trip_constraints')}\nFlights: {state.get('flight_results')}\nHotels: {state.get('hotel_results')}\nWeather: {state.get('weather_results')}\nBudget: {state.get('budget_results')}\nClearly mark assumptions and unverified availability."
    draft = generate("You are an expert travel itinerary planner.", prompt)
    return {"itinerary": draft, "approval_request": "Review the itinerary and approve or provide feedback."}

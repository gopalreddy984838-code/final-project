import asyncio
from app.agents.common import generate
from app.services.travel_data import search_web

def hotel_agent(state: dict) -> dict:
    raw = asyncio.run(search_web(f"Hotel options and recommended areas for {state['user_query']}"))
    result = generate("You are a hotel research assistant. Do not claim a booking or availability unless verified by source data.", f"Request: {state['user_query']}\nSearch results: {raw}\nSummarize options and clearly state uncertainty.")
    return {"hotel_results": result}

"""Travel-data facade. Returns honest unavailable markers rather than fabricated live inventory."""
from app.mcp.client import safe_tool_call

async def search_web(query: str):
    return await safe_tool_call("tavily_search", {"query": query})

async def airport_lookup(destination: str):
    return await safe_tool_call("list_airports", {"search": destination, "limit": 10, "offset": 0})

async def airline_lookup():
    return await safe_tool_call("list_airlines", {"search": "", "limit": 10, "offset": 0})

async def weather_lookup(city: str):
    current = await safe_tool_call("get_current_weather", {"city": city})
    forecast = await safe_tool_call("get_forecast", {"city": city})
    return {"current": current, "forecast": forecast}

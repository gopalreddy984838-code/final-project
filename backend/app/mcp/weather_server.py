"""Standalone OpenWeatherMap MCP server: python -m app.mcp.weather_server"""
import os
import requests
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("Travel Weather")
BASE = "https://api.openweathermap.org/data/2.5"

def _get(path: str, city: str):
    key = os.getenv("OPENWEATHER_API_KEY")
    if not key: raise RuntimeError("OPENWEATHER_API_KEY is not configured")
    response = requests.get(f"{BASE}/{path}", params={"q":city,"appid":key,"units":"metric"}, timeout=12)
    response.raise_for_status()
    return response.json()

@mcp.tool()
def get_current_weather(city: str):
    data = _get("weather", city)
    return {"city":data["name"],"temperature_c":data["main"]["temp"],"feels_like_c":data["main"]["feels_like"],"humidity":data["main"]["humidity"],"condition":data["weather"][0]["description"],"wind_speed":data.get("wind",{}).get("speed")}

@mcp.tool()
def get_forecast(city: str):
    data = _get("forecast", city)
    return {"city":city,"forecast":[{"datetime":x["dt_txt"],"temperature":x["main"]["temp"],"weather":x["weather"][0]["description"]} for x in data.get("list",[])[:5]]}

if __name__ == "__main__": mcp.run()

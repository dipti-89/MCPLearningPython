from typing import Any
import httpx
from urllib.parse import quote
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("weather")

### The rest of your code goes between here...
# Constants
OPENMETEO_API_BASE = "https://api.open-meteo.com/v1"
USER_AGENT = "weather-app/1.0"

# Helper function to make a request to the Open-Meteo API
async def make_openmeteo_request(url: str) -> dict[str, Any] | None:
    """Make a request to the Open-Meteo API with proper error handling."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json"
    }
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception:
            return None

# Geocoding + formatting helpers

GEOCODING_API_BASE = "https://geocoding-api.open-meteo.com/v1"
CITY_GEOCODE_CACHE: dict[str, tuple[float, float]] = {}

def format_current_weather(current: dict[str, Any]) -> str:
    return (
        "Current Weather:\n"
        f"Temperature: {current.get('temperature_2m', 'N/A')}°C\n"
        f"Feels like: {current.get('apparent_temperature', 'N/A')}°C\n"
        f"Humidity: {current.get('relative_humidity_2m', 'N/A')}%\n"
        f"Wind Speed: {current.get('wind_speed_10m', 'N/A')} km/h\n"
        f"Wind Direction: {current.get('wind_direction_10m', 'N/A')}°\n"
        f"Precipitation: {current.get('precipitation', 'N/A')} mm\n"
        f"Cloud Cover: {current.get('cloud_cover', 'N/A')}%"
    )

async def geocode_city(name: str) -> tuple[float, float] | None:
    key = name.strip().lower()
    if not key:
        return None
    if key in CITY_GEOCODE_CACHE:
        return CITY_GEOCODE_CACHE[key]
    url = f"{GEOCODING_API_BASE}/search?name={quote(name.strip())}&count=1&language=en&format=json"
    data = await make_openmeteo_request(url)
    if not data:
        return None
    results = data.get("results")
    if not results:
        return None
    first = results[0]
    lat = first.get("latitude")
    lon = first.get("longitude")
    if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
        CITY_GEOCODE_CACHE[key] = (lat, lon)
        return lat, lon
    return None

@mcp.tool()
async def get_current_weather(latitude: float, longitude: float) -> dict:
    """Get current weather for a location."""
    url = (
        f"{OPENMETEO_API_BASE}/forecast?"
        f"latitude={latitude}&longitude={longitude}&current="
        "temperature_2m,is_day,showers,cloud_cover,wind_speed_10m,wind_direction_10m,"
        "pressure_msl,snowfall,precipitation,relative_humidity_2m,apparent_temperature,"
        "rain,weather_code,surface_pressure,wind_gusts_10m"
    )
    data = await make_openmeteo_request(url)
    if not data:
        return {"error": "Unable to fetch current weather data for this location."}
    return data.get("current", {})

@mcp.tool()
async def get_city_weather(city: str) -> dict:
    """Get current weather by city name (geocodes first)."""
    if not city or not city.strip():
        return {"error": "City name required."}
    coords = await geocode_city(city)
    if not coords:
        return {"error": f"No geocoding result for '{city}'."}
    lat, lon = coords
    return await get_current_weather(lat, lon)

# ...existing code...
### ... and here.

if __name__ == "__main__":
    # Initialize and run the server
    mcp.run(transport='stdio')

# STEP 5: OpenWeatherMap API client — fetch current weather by city name
# WHY: We isolate all external API calls in one file. If the API URL or response format
#      changes, we only update this file — nothing else in the app needs to change.
#      httpx is used instead of requests because it supports async, which is required
#      in a FastAPI app so we don't block the event loop during network calls.

import os
import httpx
from fastapi import HTTPException
from dotenv import load_dotenv

load_dotenv()

# WHY: OpenWeatherMap's current weather endpoint — free tier, no rate limits for personal use.
#      metric=metric means temperatures come back in Celsius (not Kelvin or Fahrenheit).
OWM_URL = "https://api.openweathermap.org/data/2.5/weather"


async def fetch_weather(city: str) -> dict:
    """
    Call OpenWeatherMap API and return a clean dict ready to store in MongoDB.
    Raises HTTPException if the city is not found or the API key is invalid.
    """
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="OPENWEATHER_API_KEY is not configured")

    params = {
        "q": city,
        "appid": api_key,
        "units": "metric",  # WHY: metric = Celsius. Remove this for Kelvin (OWM default).
    }

    # WHY: async with creates a new httpx client for this request, then closes it cleanly.
    #      This avoids leaving open TCP connections, which would waste resources on the server.
    async with httpx.AsyncClient() as client:
        response = await client.get(OWM_URL, params=params, timeout=10.0)

    if response.status_code == 404:
        raise HTTPException(status_code=404, detail=f"City '{city}' not found")
    if response.status_code == 401:
        raise HTTPException(status_code=500, detail="Invalid OpenWeatherMap API key")
    if response.status_code != 200:
        raise HTTPException(status_code=502, detail="OpenWeatherMap API error")

    data = response.json()

    # WHY: We extract only the fields we care about and rename them to match our schema.
    #      The raw OWM response has 30+ fields — we keep it clean and focused.
    return {
        "city": data["name"],
        "country": data["sys"]["country"],
        "temperature": data["main"]["temp"],
        "feels_like": data["main"]["feels_like"],
        "humidity": data["main"]["humidity"],
        "wind_speed": data["wind"]["speed"],
        "description": data["weather"][0]["description"],
    }

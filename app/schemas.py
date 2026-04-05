# STEP 4: Pydantic schemas for request and response validation
# WHY: Pydantic is FastAPI's validation engine. We define what data comes IN (WeatherRequest)
#      and what goes OUT (WeatherResponse). FastAPI auto-generates Swagger docs from these.
#      If a request doesn't match the schema, FastAPI returns a 422 error automatically —
#      no manual validation code needed.

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class WeatherRequest(BaseModel):
    # WHY: The only input we need from the user is a city name. FastAPI + Pydantic will
    #      reject the request if this field is missing or not a string.
    city: str = Field(..., example="London", description="City name to fetch weather for")


class WeatherResponse(BaseModel):
    # WHY: We use str for id because MongoDB's ObjectId is not JSON-serializable by default.
    #      Converting it to str here means the client always gets a clean JSON response.
    id: str
    city: str
    country: str
    temperature: float
    feels_like: float
    humidity: int
    wind_speed: float
    description: str
    logged_at: datetime

    class Config:
        # WHY: populate_by_name=True lets Pydantic read from both field alias and name.
        #      This is needed when reading MongoDB documents where _id is the raw ObjectId.
        populate_by_name = True


class StatsEntry(BaseModel):
    # WHY: One stats entry per city — min/max/avg temperature across all logged readings.
    city: str
    count: int
    min_temp: float
    max_temp: float
    avg_temp: float

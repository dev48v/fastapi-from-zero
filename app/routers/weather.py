# STEP 6: Weather router — all /weather endpoints
# WHY: FastAPI's APIRouter lets us split routes into separate files instead of putting
#      everything in main.py. This keeps the code organised as the app grows.
#      Each endpoint function is async because all DB operations use await.

from datetime import datetime, timezone
from typing import List
from bson import ObjectId
from fastapi import APIRouter, HTTPException

from app.database import get_collection
from app.schemas import WeatherRequest, WeatherResponse, StatsEntry
from app.weather_client import fetch_weather

router = APIRouter(prefix="/weather", tags=["weather"])

# WHY: A helper to convert a raw MongoDB document (which has an ObjectId _id)
#      into a plain dict that matches our WeatherResponse schema.
def doc_to_response(doc: dict) -> WeatherResponse:
    return WeatherResponse(
        id=str(doc["_id"]),
        city=doc["city"],
        country=doc["country"],
        temperature=doc["temperature"],
        feels_like=doc["feels_like"],
        humidity=doc["humidity"],
        wind_speed=doc["wind_speed"],
        description=doc["description"],
        logged_at=doc["logged_at"],
    )


@router.post("", response_model=WeatherResponse, status_code=201)
async def log_weather(body: WeatherRequest):
    """
    Fetch current weather for a city from OpenWeatherMap and store it in MongoDB.
    Returns the saved document with its generated _id.
    """
    # WHY: fetch_weather handles the external API call. If the city doesn't exist,
    #      it raises an HTTPException — FastAPI catches that and returns the right HTTP status.
    weather_data = await fetch_weather(body.city)

    # WHY: We add logged_at server-side so the timestamp is always reliable,
    #      not dependent on the caller's clock.
    weather_data["logged_at"] = datetime.now(timezone.utc)

    collection = get_collection("weather_logs")
    result = await collection.insert_one(weather_data)

    # WHY: insert_one returns the new document's _id. We fetch the full document back
    #      so we can return it exactly as stored (including the generated id).
    saved = await collection.find_one({"_id": result.inserted_id})
    return doc_to_response(saved)


@router.get("", response_model=List[WeatherResponse])
async def get_all_logs():
    """
    Return all weather log entries, newest first.
    """
    collection = get_collection("weather_logs")
    # WHY: sort by logged_at descending (-1) so the most recent entry appears first.
    cursor = collection.find().sort("logged_at", -1)
    docs = await cursor.to_list(length=500)
    return [doc_to_response(d) for d in docs]


@router.get("/stats", response_model=List[StatsEntry])
async def get_stats():
    """
    Return min, max, and average temperature grouped by city across all logs.
    """
    collection = get_collection("weather_logs")
    # WHY: MongoDB's aggregation pipeline groups documents and calculates stats in the DB.
    #      This is far faster than fetching all documents and computing in Python.
    pipeline = [
        {
            "$group": {
                "_id": "$city",
                "count": {"$sum": 1},
                "min_temp": {"$min": "$temperature"},
                "max_temp": {"$max": "$temperature"},
                "avg_temp": {"$avg": "$temperature"},
            }
        },
        {"$sort": {"_id": 1}},  # sort cities alphabetically
    ]
    cursor = collection.aggregate(pipeline)
    results = await cursor.to_list(length=200)
    return [
        StatsEntry(
            city=r["_id"],
            count=r["count"],
            min_temp=round(r["min_temp"], 2),
            max_temp=round(r["max_temp"], 2),
            avg_temp=round(r["avg_temp"], 2),
        )
        for r in results
    ]


@router.get("/{city}", response_model=List[WeatherResponse])
async def get_logs_by_city(city: str):
    """
    Return all weather logs for a specific city (case-insensitive).
    """
    collection = get_collection("weather_logs")
    # WHY: $regex with $options "i" means case-insensitive match.
    #      "London" and "london" will both find the same records.
    cursor = collection.find(
        {"city": {"$regex": f"^{city}$", "$options": "i"}}
    ).sort("logged_at", -1)
    docs = await cursor.to_list(length=500)
    if not docs:
        raise HTTPException(status_code=404, detail=f"No logs found for city '{city}'")
    return [doc_to_response(d) for d in docs]


@router.delete("/{log_id}", status_code=204)
async def delete_log(log_id: str):
    """
    Delete a specific weather log entry by its MongoDB ObjectId.
    Returns 204 No Content on success.
    """
    # WHY: MongoDB uses ObjectId (not plain int) as _id. We must convert the string
    #      the user sends into an ObjectId before querying. If it's not a valid ObjectId
    #      format, bson raises an error — we catch it and return a 400.
    try:
        oid = ObjectId(log_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid log id format")

    collection = get_collection("weather_logs")
    result = await collection.delete_one({"_id": oid})

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Log entry not found")
    # WHY: 204 No Content is the correct HTTP status for a successful delete with no body.

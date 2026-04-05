# STEP 3: Async MongoDB connection using motor
# WHY: motor is the official async MongoDB driver for Python. It lets FastAPI handle
#      database operations without blocking — while one request waits for MongoDB,
#      FastAPI can serve other requests. This is the key advantage of async over sync.

import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

# WHY: We store the client at module level so all requests share the same connection pool.
#      Creating a new MongoClient per request would be very slow and wasteful.
_client: AsyncIOMotorClient = None
_db = None


async def connect_db():
    """Open the MongoDB connection when the FastAPI app starts."""
    global _client, _db
    mongodb_url = os.getenv("MONGODB_URL")
    if not mongodb_url:
        raise RuntimeError("MONGODB_URL environment variable is not set")
    # WHY: AsyncIOMotorClient creates a connection pool automatically.
    #      We point it at our Atlas cluster and select the database by name.
    _client = AsyncIOMotorClient(mongodb_url)
    _db = _client["weather_logger"]
    print("Connected to MongoDB Atlas")


async def close_db():
    """Close the MongoDB connection when the FastAPI app shuts down."""
    global _client
    if _client:
        _client.close()
        print("MongoDB connection closed")


def get_collection(name: str):
    # WHY: A helper so routers can get any collection by name without importing _db directly.
    #      Keeps the database coupling in one place — easy to swap later if needed.
    return _db[name]

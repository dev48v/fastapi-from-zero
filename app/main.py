# STEP 2: FastAPI application entry point — app init, CORS, lifespan, and health check
# WHY: main.py is the first file FastAPI reads. We configure CORS here so any frontend
#      (or Swagger UI) can call our API. The lifespan context manager is the modern
#      FastAPI way to run startup/shutdown logic (replaces on_event decorators).

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import connect_db, close_db
from app.routers import weather


@asynccontextmanager
async def lifespan(app: FastAPI):
    # WHY: connect to MongoDB once when the server starts, not on every request.
    #      This reuses the same connection pool across the app's lifetime.
    await connect_db()
    yield
    # WHY: close the connection cleanly when the server shuts down.
    await close_db()


app = FastAPI(
    title="Weather Logger API",
    description="Log and query weather data for any city using OpenWeatherMap + MongoDB Atlas",
    version="1.0.0",
    lifespan=lifespan,
)

# WHY: CORS (Cross-Origin Resource Sharing) lets browsers call this API from any origin.
#      Without this, a frontend on a different domain would be blocked by the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register the weather router — all /weather routes live in routers/weather.py
app.include_router(weather.router)


@app.get("/health")
async def health_check():
    # WHY: Render and other platforms ping /health to verify the service is alive.
    #      A simple 200 response is enough to pass the health check.
    return {"status": "ok"}

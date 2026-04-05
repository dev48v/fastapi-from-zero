# fastapi-from-zero

**Day 7 of TechFromZero** — a real Weather Logger API built with Python, FastAPI, and MongoDB Atlas. Deployed live on Render for free.

## Quick Start

```bash
git clone https://github.com/dev48v/fastapi-from-zero.git
cd fastapi-from-zero
python -m venv venv
venv\Scripts\activate       # Windows
# source venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
cp .env.example .env        # fill in your keys
uvicorn app.main:app --reload
```

Open `http://localhost:8000/docs` for the interactive Swagger UI.

You need:
- **OpenWeatherMap API key** — free at [openweathermap.org](https://openweathermap.org/api) (takes ~2h to activate)
- **MongoDB Atlas** — free M0 cluster at [mongodb.com/atlas](https://www.mongodb.com/atlas)

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/weather` | Fetch weather for a city + save to MongoDB |
| GET | `/weather` | List all logged entries (newest first) |
| GET | `/weather/{city}` | Filter logs by city name |
| DELETE | `/weather/{id}` | Delete a log entry by id |
| GET | `/weather/stats` | Min/max/avg temperature per city |

### Example: Log weather for London

```bash
curl -X POST http://localhost:8000/weather \
  -H "Content-Type: application/json" \
  -d '{"city": "London"}'
```

Response:
```json
{
  "id": "6613a4f2c3b2a1e4f5d6c7b8",
  "city": "London",
  "country": "GB",
  "temperature": 12.3,
  "feels_like": 10.1,
  "humidity": 78,
  "wind_speed": 4.2,
  "description": "light rain",
  "logged_at": "2026-04-05T14:30:00Z"
}
```

---

## Step-by-Step Guide

Each commit = one concept. Read through these in order to understand how the app is built from scratch.

### STEP 1 — Project scaffold
**What:** Create the folder structure, `requirements.txt`, and `.env.example`.

**Why:** A clean starting point. `requirements.txt` pins exact versions so the app works the same on your machine and on Render.

**Key files:** `requirements.txt`, `.env.example`, `app/__init__.py`

---

### STEP 2 — FastAPI app init
**What:** Create `app/main.py` with the FastAPI instance, CORS middleware, and a `/health` endpoint.

**Why:** CORS lets any frontend (or the Swagger UI) call our API from a browser. The `lifespan` context manager connects to MongoDB once on startup instead of reconnecting on every request.

**Key file:** `app/main.py`

---

### STEP 3 — Async MongoDB connection
**What:** Create `app/database.py` using motor (the async MongoDB driver for Python).

**Why:** FastAPI is async. If you use a sync database driver (like pymongo directly), every DB call blocks the entire server. Motor is non-blocking — while one request waits for MongoDB, the server handles other requests.

**Key file:** `app/database.py`

---

### STEP 4 — Pydantic schemas
**What:** Define `WeatherRequest` (input) and `WeatherResponse` (output) in `app/schemas.py`.

**Why:** Pydantic validates data automatically. If the user sends `{"city": 123}` (number instead of string), FastAPI returns a 422 error before your code even runs. Schemas also generate the Swagger docs automatically.

**Key file:** `app/schemas.py`

---

### STEP 5 — OpenWeatherMap client
**What:** Create `app/weather_client.py` with an async `fetch_weather(city)` function using httpx.

**Why:** httpx is the async version of requests. We isolate the external API call in its own file so the rest of the app doesn't need to know about OpenWeatherMap at all. If the API changes, we update one file.

**Key file:** `app/weather_client.py`

---

### STEP 6 — Weather endpoints
**What:** Build all 5 endpoints in `app/routers/weather.py`.

**Why:** FastAPI's `APIRouter` keeps routes in separate files. `POST /weather` fetches from OpenWeatherMap and stores in MongoDB. `GET /weather/stats` uses MongoDB's aggregation pipeline to calculate min/max/avg in the database — much faster than fetching all records and calculating in Python.

**Key file:** `app/routers/weather.py`

---

### STEP 7 — Render deploy config
**What:** Add `render.yaml` with build command, start command, and env var placeholders.

**Why:** `render.yaml` is Infrastructure as Code — the deployment config lives in the repo, not in a dashboard. `$PORT` must be used instead of a hardcoded port because Render assigns the port dynamically.

**Key file:** `render.yaml`

---

### STEP 8 — README + docs
**What:** This file. Plus `LINKEDIN.md` and `linkedin-image.html`.

**Why:** A project without a README is hard to use. Every beginner-friendly project needs a clear quick start and a step-by-step explanation of every decision.

---

## Deploy to Render (Free)

1. Push this repo to GitHub
2. Go to [render.com](https://render.com) → New Web Service → connect your repo
3. Render auto-detects `render.yaml`
4. Add env vars in the Render dashboard:
   - `OPENWEATHER_API_KEY` — your OpenWeatherMap key
   - `MONGODB_URL` — your Atlas connection string
5. Deploy — your API is live at `https://fastapi-from-zero.onrender.com`

---

## Architecture

```
Client (curl / Swagger UI / any frontend)
                ↓
        Render (free hosting)
                ↓
   FastAPI + motor (async Python)
     ├── Pydantic — validates input/output
     ├── httpx — calls OpenWeatherMap
     └── motor — talks to MongoDB Atlas
                ↓
     MongoDB Atlas (free M0 cluster)
     Collection: weather_logs
```

---

*Day 7 of the [TechFromZero series](https://dev48v.infy.uk/techfromzero.php) — one real project per day, built from scratch.*

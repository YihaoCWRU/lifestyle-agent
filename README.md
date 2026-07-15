# Lifestyle-Agent

Lifestyle-Agent is a full-stack adaptive lifestyle planning agent. It combines a React dashboard, FastAPI backend, persistent user memory, weather/calendar/place-aware planning, and a Hermes feedback loop that updates user preferences and recommendation weights over time.

## MVP features

- Simple username/email login
- Daily and intent-based lifestyle plan generation
- Calendar availability, weather, location, transport, and energy-aware planning
- Mockable weather and places providers with optional Open-Meteo integration
- Persistent profiles, plans, feedback, weights, and metrics
- Hermes profile and weight optimization from feedback
- Metrics dashboard for satisfaction, preference match, feedback adoption, and acceptance rate
- PostgreSQL schema and Docker Compose deployment

## Quick start

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

### Frontend

```powershell
cd frontend
pnpm install
pnpm dev
```

Open http://localhost:5173 and use any email or username to sign in.

### Docker Compose

```powershell
docker compose up --build
```

The frontend runs on http://localhost:5173 and the backend runs on http://localhost:8000.

## Environment

Copy `.env.example` to `.env` for local configuration. The MVP works without external API keys by using deterministic local providers. Set `OPEN_METEO_ENABLED=true` to use the public Open-Meteo weather API.

## Optional DeepSeek planning

The backend can enhance the local rule-generated plan with DeepSeek when `DEEPSEEK_API_KEY` is available. The key is read only from the environment or `.env`; do not commit real keys.

PowerShell example:

```powershell
cd backend
$env:DEEPSEEK_API_KEY="your_key_here"
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

Without `DEEPSEEK_API_KEY`, the app automatically uses the deterministic local planner.
## Optional AMap places

Set `AMAP_API_KEY` to enable real AMap/Gaode geocoding and nearby place search. The backend geocodes the requested location, searches nearby POIs based on the user intent, and falls back to local demo places when AMap has no result or the key is absent.

PowerShell example:

```powershell
cd backend
$env:AMAP_API_KEY="your_amap_key_here"
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

AMap works best for China locations such as `上海人民广场`, `北京三里屯`, or `杭州西湖`.
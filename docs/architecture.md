# Architecture

Lifestyle-Agent follows a modular full-stack architecture:

1. React frontend collects user context, displays generated plans, submits feedback, and visualizes metrics.
2. FastAPI exposes REST endpoints for login, planning, feedback, and metrics.
3. Agent services compose calendar, weather, places, planner, feedback, and Hermes optimization logic.
4. SQLAlchemy repositories persist users, profiles, plans, feedback, recommendation weights, and metrics.
5. PostgreSQL stores production data. SQLite is used automatically when `DATABASE_URL` is not set.

The MVP keeps providers deterministic and locally runnable. External APIs are isolated behind service classes so Google Calendar, Google Places, and richer weather providers can be added without changing the API contract.

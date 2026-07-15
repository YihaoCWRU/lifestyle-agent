# Local Calendar, AMap Routes, and DeepSeek Hermes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add local availability blocks, robust AMap routes, and idempotent explicit/implicit learning.

**Architecture:** Keep external integrations isolated in agents. Route enrichment happens after POI scoring and is bounded by a small in-memory cache. Hermes accepts sanitized structured suggestions but the deterministic optimizer owns all mutations; feedback and behavior rows provide idempotency keys and audit fields.

**Tech Stack:** FastAPI, Pydantic v2, SQLAlchemy 2, httpx, pytest, React, TypeScript, Vite.

## Global Constraints

- Never log API keys or raw provider payloads.
- Preserve rule-based fallbacks for AMap and DeepSeek failures.
- Use one profile mutation per unique feedback/event id.
- Route only the top 3 ranked candidates and cache valid complete route facts.

---

### Task 1: Availability Blocks

**Files:**
- Modify: `backend/app/agents/calendar.py`, `backend/app/schemas/api.py`, `backend/app/services/planning.py`
- Test: `backend/tests/test_calendar.py`

- [ ] Write failing tests for subtraction, longest free slot, and no free slot.
- [ ] Implement `CalendarAgent.get_availability(start, end, busy_blocks)` with minute conversion, clipped valid blocks, and a `ValueError` if no slots remain.
- [ ] Pass `request.busy_blocks` into planning context.
- [ ] Run `backend/.venv/Scripts/python.exe -m pytest backend/tests/test_calendar.py -q`.

### Task 2: Robust AMap Routing

**Files:**
- Modify: `backend/app/agents/places.py`, `backend/app/agents/planner.py`, `backend/app/core/config.py`
- Test: `backend/tests/test_amap_routes.py`

- [ ] Write failing parser tests for walking, driving, transit alternative selection, missing route fields, numeric strings, unsupported transport, timeout, cache hit, and top-3 request cap.
- [ ] Add `RouteFact`, a TTL in-memory cache, and parser helpers returning a route only when both positive distance and duration exist.
- [ ] Enrich only the three highest-ranked POIs with route facts, preserving estimates on integration failures.
- [ ] Add route source/mode/duration to plan output and use route distance/duration for scoring.
- [ ] Run `backend/.venv/Scripts/python.exe -m pytest backend/tests/test_amap_routes.py -q`.

### Task 3: Audited DeepSeek Hermes

**Files:**
- Create: `backend/app/agents/hermes_llm.py`
- Modify: `backend/app/agents/feedback.py`, `backend/app/services/planning.py`, `backend/app/schemas/api.py`
- Test: `backend/tests/test_hermes_llm.py`

- [ ] Write failing tests for valid JSON, empty JSON, invalid tags, duplicate/excess tags, truncated rationale, timeout, and fallback equivalence.
- [ ] Implement `DeepSeekHermesReflector.reflect(...)` to accept only the known taxonomy, deduplicate, cap tags at 5 and rationale at 240 characters.
- [ ] Keep `HermesOptimizer.update(...)` deterministic and return a structured final-modification list; expose model suggestion and final modifications separately.
- [ ] Run `backend/.venv/Scripts/python.exe -m pytest backend/tests/test_hermes_llm.py -q`.

### Task 4: Idempotent Feedback and Implicit Behavior

**Files:**
- Modify: `backend/app/models/entities.py`, `backend/app/schemas/api.py`, `backend/app/api/routes.py`, `backend/app/services/planning.py`
- Test: `backend/tests/test_learning_events.py`

- [ ] Write failing tests for duplicate feedback id, duplicate event id, single weak event, evidence threshold, transport-change signal, ignored-category signal, and decay.
- [ ] Add unique `feedback_id` to `Feedback`; add `BehaviorEvent` with unique `(user_id, event_id)` and an audit payload. Add schema migration-safe metadata creation for local SQLite.
- [ ] Add `POST /api/behavior-events`; aggregate only recent events meeting threshold and apply deterministic tags once per accepted event.
- [ ] Return duplicate outcomes without a second mutation.
- [ ] Run `backend/.venv/Scripts/python.exe -m pytest backend/tests/test_learning_events.py -q`.

### Task 5: Frontend Interaction Capture

**Files:**
- Modify: `frontend/src/App.tsx`, `frontend/src/lib/api.ts`, `frontend/src/types/api.ts`

- [ ] Add local start/end controls and busy-block add/remove controls.
- [ ] Include blocks in both planning requests and show route source/mode/duration.
- [ ] Generate UUIDs for feedback and behavior events; send place-open, route-mode-change, early-end, and recommendation-ignore events only on actual user interaction.
- [ ] Display the model suggestion and final applied modifications in feedback status.
- [ ] Run `npm run build` in `frontend`.

### Task 6: Full Verification

**Files:**
- Modify: `README.md`, `.env.example`

- [ ] Document optional AMap routing and DeepSeek Hermes configuration without secrets.
- [ ] Run `backend/.venv/Scripts/python.exe -m pytest -q` in `backend`.
- [ ] Run `npm run build` in `frontend`.
- [ ] Exercise the API with mocked provider tests, then restart local services and check `/health`.

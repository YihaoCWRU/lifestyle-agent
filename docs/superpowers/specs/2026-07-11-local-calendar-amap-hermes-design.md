# Local Calendar, AMap Routes, and DeepSeek Hermes Design

## Goal

Make daily plans respect manually entered local busy periods, use real AMap travel routes, and learn from feedback through a guarded DeepSeek reflection step.

## Scope

- The client sends a local planning window and zero or more `{ start, end, title? }` busy blocks. The backend subtracts valid overlapping blocks and selects the longest remaining slot. No calendar account, OAuth flow, or timezone conversion is added.
- AMap candidate POIs receive a route query after discovery. Walking, driving, and transit are selected from the user's transport preference. Route duration and distance replace straight-line estimates only when AMap returns a complete route. Route calls are capped to the top 3 scored POIs per plan and cached by origin, destination, and transport mode. A successful response with no usable route, missing duration/distance, unsupported transport, or a timeout uses the existing POI-derived estimate instead.
- AMap route parsing accepts numeric strings and numbers. For transit responses with multiple alternatives, the shortest-duration viable option is selected. Each plan records whether its values come from AMap or fallback estimation.
- DeepSeek receives feedback context and returns JSON tags plus an optional concise learning rationale. Tags are constrained to the existing Hermes taxonomy, deduplicated, and capped; rationale is length-limited. Empty JSON, invalid taxonomy tags, malformed output, and network timeout use keyword classification. The existing deterministic optimizer remains the sole mutator of profiles and weights, so LLM output cannot introduce arbitrary preference changes.
- Learning combines explicit feedback, implicit behavior, and long-term patterns. The client records idempotent behavior events for place clicks, route edits, early plan endings, repeated category selection, walking-to-taxi changes, and repeatedly ignored recommendation categories. A bounded aggregator turns repeated events into the same validated taxonomy used by Hermes; isolated clicks never change a profile. Long-term patterns use recent event counts with a minimum-evidence threshold and decay, so stale habits cannot dominate newer explicit feedback.

## API and UI

- `PlanRequest` and `CustomPlanRequest` gain `busy_blocks`.
- Plan output gains `route_mode`, `route_duration_minutes`, and `route_source`; existing `distance_km` and `walking_minutes` represent the selected route whenever available.
- The planning form gets start/end time inputs and editable busy blocks. The plan card shows route mode and actual route duration.
- `FeedbackRequest` gains a client-generated `feedback_id`. Its value is persisted with a uniqueness constraint scoped to the user. Repeated submissions with the same id return the original outcome and never mutate preferences or weights again.
- Feedback records and response expose the sanitized model suggestion separately from the final deterministic modifications. The latter is the only source of profile mutation. A model result that produces the same usable tags as fallback must yield the same optimizer result.
- `BehaviorEventRequest` adds `event_id`, `plan_id`, `event_type`, optional `place_category`, optional `from_transport`, optional `to_transport`, and optional `occurred_at`. Event ids are unique per user, making retry deliveries idempotent. Valid event types are `place_clicked`, `route_modified`, `plan_ended_early`, `category_selected`, `transport_changed`, and `recommendation_ignored`.
- A behavior endpoint records the raw event and returns whether it was a duplicate plus the current learning outcome. The UI emits it when a user opens a place, changes route transport, ends a plan early, or dismisses/replaces a recommendation; it never fabricates events.

## Error Handling

- Invalid blocks (bad format, end not after start) are ignored. A fully occupied planning window returns the existing plan-generation validation error.
- AMap and DeepSeek network or malformed-response failures are swallowed at the integration boundary and use deterministic fallbacks. Route-cache misses only cache complete valid routes; fallback estimates are not cached as route facts.
- `feedback_id` and behavior event collisions are idempotent retries. Unknown event types, missing required event context, and client timestamps outside a small validation window are rejected without changing the profile.

## Tests

- Calendar tests cover block subtraction, longest-slot selection, and a fully occupied window.
- Route tests cover walking, driving, transit response parsing; successful response with no route; missing duration/distance; numeric-string parsing; transit alternative selection; timeout; unsupported transport; top-3 call cap; and route-cache hits without network calls.
- Hermes tests cover valid DeepSeek JSON, empty JSON, invalid taxonomy tags, duplicate/excess tags, overlong rationale, malformed output, network timeout, and deterministic preference updates. Identical usable DeepSeek and fallback tags must result in identical optimizer updates.
- Feedback submission tests cover a duplicate `feedback_id` retry and prove that profile weights change exactly once.
- Behavior tests cover event-id retry safety, each supported implicit signal, minimum-evidence gating, recency decay, ignored-category learning, and an assertion that a single weak signal does not alter profile weights.

## Non-goals

- Google/Outlook OAuth, route polyline rendering, map embedding, real-time location tracking, and unbounded autonomous profile edits.

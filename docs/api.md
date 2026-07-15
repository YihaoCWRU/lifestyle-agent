# API

## POST /api/users/login
Creates or loads a user and default preference memory.

## POST /api/plans/daily
Generates a daily plan from location, availability, weather, energy level, and optional manual intent.

## POST /api/plans/custom
Generates an intent-based plan using the same planning graph.

## POST /api/feedback
Stores rating and acceptance feedback, extracts learning tags, updates Hermes profile memory and weights, and recalculates metrics.

## GET /api/metrics/{user_id}
Returns aggregate recommendation quality metrics.

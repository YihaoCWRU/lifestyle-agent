from dataclasses import dataclass
from time import monotonic
from typing import TYPE_CHECKING

import httpx

from app.core.config import settings

if TYPE_CHECKING:
    from app.agents.places import PlaceCandidate


@dataclass(frozen=True)
class RouteFact:
    mode: str
    distance_km: float
    duration_minutes: int
    source: str = "amap"


class AMapRouteAgent:
    _cache: dict[tuple[str, str, str], tuple[float, RouteFact]] = {}
    _cache_ttl_seconds = 600
    _mode_map = {"walking": "walking", "driving": "driving", "public transit": "transit", "transit": "transit"}

    def enrich(self, origin: str | None, places: list["PlaceCandidate"], transport: str) -> list["PlaceCandidate"]:
        mode = self._mode_map.get((transport or "").lower())
        if not origin or not mode:
            return places
        for place in places[:3]:
            if place.longitude is None or place.latitude is None:
                continue
            destination = f"{place.longitude},{place.latitude}"
            try:
                fact = self.route_for(origin, destination, mode)
            except httpx.HTTPError:
                fact = None
            if fact:
                place.distance_km = fact.distance_km
                place.walking_minutes = fact.duration_minutes
                place.route_mode = fact.mode
                place.route_duration_minutes = fact.duration_minutes
                place.route_source = fact.source
        return places

    def route_for(self, origin: str, destination: str, mode: str) -> RouteFact | None:
        key = (origin, destination, mode)
        cached = self._cache.get(key)
        if cached and monotonic() - cached[0] < self._cache_ttl_seconds:
            return cached[1]
        data = self._request_route(origin, destination, mode)
        fact = self.parse_route(mode, data)
        if fact:
            self._cache[key] = (monotonic(), fact)
        return fact

    def _request_route(self, origin: str, destination: str, mode: str) -> dict:
        endpoint = {"walking": "direction/walking", "driving": "direction/driving", "transit": "direction/transit/integrated"}.get(mode)
        if not endpoint or not settings.amap_api_key:
            return {}
        with httpx.Client(timeout=settings.amap_timeout_seconds) as client:
            response = client.get(
                f"{settings.amap_base_url.rstrip('/')}/{endpoint}",
                params={"key": settings.amap_api_key, "origin": origin, "destination": destination},
            )
            response.raise_for_status()
            return response.json()

    def parse_route(self, transport: str, data: dict) -> RouteFact | None:
        mode = self._mode_map.get((transport or "").lower())
        if not mode or data.get("status") != "1":
            return None
        route = data.get("route") if isinstance(data.get("route"), dict) else {}
        options = route.get("transits") if mode == "transit" else route.get("paths")
        if not isinstance(options, list):
            return None
        facts = [self._fact_from_option(mode, option) for option in options if isinstance(option, dict)]
        facts = [fact for fact in facts if fact]
        return min(facts, key=lambda fact: fact.duration_minutes) if facts else None

    def _fact_from_option(self, mode: str, option: dict) -> RouteFact | None:
        duration = self._positive_number(option.get("duration"))
        distance = self._positive_number(option.get("distance"))
        if duration is None or distance is None:
            return None
        return RouteFact(mode=mode, duration_minutes=max(1, round(duration / 60)), distance_km=round(distance / 1000, 2))

    def _positive_number(self, value) -> float | None:
        try:
            number = float(value)
            return number if number > 0 else None
        except (TypeError, ValueError):
            return None

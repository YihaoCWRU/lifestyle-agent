from dataclasses import dataclass

import httpx

from app.core.config import settings
from app.models import UserProfile

@dataclass
class PlaceCandidate:
    name: str
    category: str
    distance_km: float
    walking_minutes: int
    rating: float
    indoor: bool
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    maps_url: str | None = None
    source: str = "mock"
    route_mode: str | None = None
    route_duration_minutes: int | None = None
    route_source: str = "estimate"

class PlacesAgent:
    def resolve_coordinates(self, location: str) -> str | None:
        if not settings.amap_api_key:
            return None
        try:
            return self._geocode(location)
        except (httpx.HTTPError, KeyError, TypeError):
            return None

    def search(self, location: str, profile: UserProfile, weather_suitability: str, intent: str | None = None, origin_coordinates: str | None = None) -> list[PlaceCandidate]:
        if settings.amap_api_key:
            amap_places = self._search_amap(location, profile, weather_suitability, intent, origin_coordinates)
            if amap_places:
                return amap_places
        return self._mock_search(location, profile, weather_suitability, intent)

    def _search_amap(self, location: str, profile: UserProfile, weather_suitability: str, intent: str | None, origin_coordinates: str | None = None) -> list[PlaceCandidate]:
        try:
            center = origin_coordinates or self._geocode(location)
            if not center:
                return []
            keywords, category = self._keywords_for_intent(intent)
            radius = int((profile.max_distance_km if profile.max_distance_km is not None else 3.0) * 1000) + 1000
            candidates: list[PlaceCandidate] = []
            with httpx.Client(timeout=settings.amap_timeout_seconds) as client:
                for keyword in keywords:
                    response = client.get(
                        f"{settings.amap_base_url.rstrip('/')}/place/around",
                        params={
                            "key": settings.amap_api_key,
                            "location": center,
                            "keywords": keyword,
                            "radius": radius,
                            "offset": 8,
                            "page": 1,
                            "extensions": "all",
                        },
                    )
                    response.raise_for_status()
                    data = response.json()
                    if data.get("status") != "1":
                        continue
                    candidates.extend(self._parse_amap_pois(data.get("pois", []), category))
            filtered = self._weather_filter(candidates, weather_suitability)
            return self._dedupe(filtered)[:8]
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            return []

    def _geocode(self, address: str) -> str | None:
        with httpx.Client(timeout=settings.amap_timeout_seconds) as client:
            response = client.get(
                f"{settings.amap_base_url.rstrip('/')}/geocode/geo",
                params={"key": settings.amap_api_key, "address": address},
            )
            response.raise_for_status()
        data = response.json()
        geocodes = data.get("geocodes") or []
        if data.get("status") != "1" or not geocodes:
            return None
        return geocodes[0].get("location")

    def _parse_amap_pois(self, pois: list[dict], category: str) -> list[PlaceCandidate]:
        places: list[PlaceCandidate] = []
        for poi in pois:
            distance_m = self._safe_float(poi.get("distance"), 1000)
            lon, lat = self._parse_location(poi.get("location"))
            biz_ext = poi.get("biz_ext") if isinstance(poi.get("biz_ext"), dict) else {}
            rating = self._safe_float(biz_ext.get("rating"), 4.2)
            address = self._address_from_poi(poi)
            name = str(poi.get("name") or "Unnamed place")
            maps_url = f"https://uri.amap.com/marker?position={lon},{lat}&name={name}" if lon and lat else None
            places.append(
                PlaceCandidate(
                    name=name,
                    category=category,
                    distance_km=round(distance_m / 1000, 2),
                    walking_minutes=max(3, round(distance_m / 80)),
                    rating=rating,
                    indoor=category in {"food", "cafe", "museum"},
                    address=address,
                    latitude=lat,
                    longitude=lon,
                    maps_url=maps_url,
                    source="amap",
                )
            )
        return places

    def _keywords_for_intent(self, intent: str | None) -> tuple[list[str], str]:
        text = (intent or "").lower()
        if any(word in text for word in ["coffee", "cafe", "咖啡"]):
            return ["咖啡", "咖啡馆"], "cafe"
        if any(word in text for word in ["museum", "art", "展", "博物馆", "美术馆"]):
            return ["博物馆", "美术馆"], "museum"
        if any(word in text for word in ["walk", "park", "relax", "散步", "公园"]):
            return ["公园", "商场"], "park"
        return ["餐厅", "小吃", "咖啡"], "food"

    def _weather_filter(self, places: list[PlaceCandidate], weather_suitability: str) -> list[PlaceCandidate]:
        if weather_suitability != "low":
            return places
        return [place for place in places if place.indoor or place.walking_minutes <= 15]

    def _mock_search(self, location: str, profile: UserProfile, weather_suitability: str, intent: str | None = None) -> list[PlaceCandidate]:
        intent_text = (intent or "").lower()
        max_distance = profile.max_distance_km if profile.max_distance_km is not None else 3.0
        base = [
            PlaceCandidate("Local Food Market", "food", 1.2, 15, 4.6, True),
            PlaceCandidate("Quiet Neighborhood Cafe", "cafe", 0.8, 10, 4.4, True),
            PlaceCandidate("Lakefront Walking Loop", "walk", 2.4, 30, 4.7, False),
            PlaceCandidate("Small City Museum", "museum", 1.6, 20, 4.5, True),
            PlaceCandidate("Community Garden", "park", 1.1, 14, 4.3, False),
        ]
        if "food" in intent_text or "eat" in intent_text:
            base.insert(0, PlaceCandidate("Family-Run Noodle Shop", "food", 0.9, 11, 4.7, True))
        if "explore" in intent_text:
            base.insert(0, PlaceCandidate("Historic Arcade Walk", "walk", 1.7, 22, 4.6, True))
        return [place for place in self._weather_filter(base, weather_suitability) if place.distance_km <= max_distance + 1]

    def _dedupe(self, places: list[PlaceCandidate]) -> list[PlaceCandidate]:
        seen: set[str] = set()
        result: list[PlaceCandidate] = []
        for place in places:
            key = f"{place.name}|{place.address}"
            if key in seen:
                continue
            seen.add(key)
            result.append(place)
        return result

    def _address_from_poi(self, poi: dict) -> str:
        parts = [poi.get("pname"), poi.get("cityname"), poi.get("adname"), poi.get("address")]
        clean = [str(part) for part in parts if isinstance(part, str) and part]
        return "".join(clean)

    def _parse_location(self, value: str | None) -> tuple[float | None, float | None]:
        if not value or "," not in value:
            return None, None
        lon_text, lat_text = value.split(",", 1)
        return self._safe_float(lon_text, None), self._safe_float(lat_text, None)

    def _safe_float(self, value, fallback):
        try:
            return float(value)
        except (TypeError, ValueError):
            return fallback

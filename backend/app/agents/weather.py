from dataclasses import dataclass

import httpx

from app.core.config import settings


@dataclass
class WeatherResult:
    condition: str
    temperature_c: float
    outdoor_suitability: str
    recommendation: str
    source: str


class WeatherAgent:
    async def get_weather(self, location: str, override: str | None = None, coordinates: str | None = None) -> WeatherResult:
        if override:
            return self._classify(override, 18, "manual")
        if coordinates and settings.amap_api_key:
            try:
                current = await self._fetch_amap_current(coordinates)
                return self._classify(self._condition_from_amap(str(current["weather"])), float(current["temperature"]), "amap")
            except (httpx.HTTPError, KeyError, TypeError, ValueError):
                pass
        if settings.open_meteo_enabled:
            try:
                latitude, longitude = self._coordinates(coordinates) if coordinates else await self._geocode_location(location)
                current = await self._fetch_current(latitude, longitude)
                return self._classify(self._condition_for_code(int(current.get("weather_code", 0))), float(current["temperature_2m"]), "open_meteo")
            except (httpx.HTTPError, KeyError, TypeError, ValueError):
                pass
        return WeatherResult("unknown", 0, "low", "weather data is unavailable; prefer indoor or easily adjustable activities", "unavailable")

    async def _geocode_location(self, location: str) -> tuple[float, float]:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": location, "count": 1, "language": "zh"})
            response.raise_for_status()
        result = response.json().get("results") or []
        if not result:
            raise ValueError("Location could not be geocoded")
        return float(result[0]["latitude"]), float(result[0]["longitude"])

    async def _fetch_current(self, latitude: float, longitude: float) -> dict:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get("https://api.open-meteo.com/v1/forecast", params={"latitude": latitude, "longitude": longitude, "current": "temperature_2m,weather_code"})
            response.raise_for_status()
        return response.json().get("current", {})

    async def _fetch_amap_current(self, coordinates: str) -> dict:
        async with httpx.AsyncClient(timeout=settings.amap_timeout_seconds) as client:
            reverse = await client.get(
                f"{settings.amap_base_url.rstrip('/')}/geocode/regeo",
                params={"key": settings.amap_api_key, "location": coordinates},
            )
            reverse.raise_for_status()
            component = reverse.json().get("regeocode", {}).get("addressComponent", {})
            adcode = component.get("adcode")
            if not adcode:
                raise ValueError("AMap reverse geocode returned no adcode")
            weather = await client.get(
                f"{settings.amap_base_url.rstrip('/')}/weather/weatherInfo",
                params={"key": settings.amap_api_key, "city": adcode, "extensions": "base"},
            )
            weather.raise_for_status()
        lives = weather.json().get("lives") or []
        if weather.json().get("status") != "1" or not lives:
            raise ValueError("AMap weather returned no live observation")
        return lives[0]

    def _coordinates(self, value: str) -> tuple[float, float]:
        longitude, latitude = [float(part) for part in value.split(",", 1)]
        return latitude, longitude

    def _condition_for_code(self, code: int) -> str:
        if code in {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82}:
            return "rainy"
        if code in {71, 73, 75, 77, 85, 86}:
            return "snowy"
        if code in {95, 96, 99}:
            return "stormy"
        return "clear"

    def _condition_from_amap(self, condition: str) -> str:
        if any(token in condition for token in ["雨", "雷", "阵雨"]):
            return "rainy"
        if "雪" in condition:
            return "snowy"
        if any(token in condition for token in ["阴", "多云"]):
            return "cloudy"
        return "clear"

    def _classify(self, condition: str, temperature: float, source: str) -> WeatherResult:
        normalized = condition.lower()
        bad_weather = any(word in normalized for word in ["rain", "snow", "storm", "wind", "雨", "雪", "雷"])
        cold_or_hot = temperature < 4 or temperature > 32
        suitability = "low" if bad_weather or cold_or_hot else "high"
        recommendation = "prefer indoor or short walking activities" if suitability == "low" else "outdoor activities are suitable"
        return WeatherResult(normalized, round(temperature, 1), suitability, recommendation, source)

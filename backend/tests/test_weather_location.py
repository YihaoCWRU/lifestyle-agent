import asyncio

import httpx

from app.agents.weather import WeatherAgent


def test_weather_uses_supplied_location_coordinates(monkeypatch):
    async def fake_fetch(self, latitude, longitude):
        assert (latitude, longitude) == (31.23, 121.47)
        return {"temperature_2m": 27.5, "weather_code": 0}

    monkeypatch.setattr(WeatherAgent, "_fetch_current", fake_fetch)
    result = asyncio.run(WeatherAgent().get_weather("Shanghai", coordinates="121.47,31.23"))

    assert result.temperature_c == 27.5
    assert result.condition == "clear"


def test_weather_failure_never_claims_clear_skies(monkeypatch):
    async def fail_fetch(self, latitude, longitude):
        raise httpx.ConnectError("provider unavailable")

    monkeypatch.setattr(WeatherAgent, "_fetch_current", fail_fetch)
    result = asyncio.run(WeatherAgent().get_weather("Shanghai", coordinates="121.47,31.23"))

    assert result.condition == "unknown"
    assert result.outdoor_suitability == "low"


def test_weather_prefers_amap_live_weather_when_available(monkeypatch):
    async def fake_amap(self, coordinates):
        assert coordinates == "119.954218,30.527567"
        return {"weather": "中雨", "temperature": "27"}

    monkeypatch.setattr("app.agents.weather.settings.amap_api_key", "test-key")
    monkeypatch.setattr(WeatherAgent, "_fetch_amap_current", fake_amap)
    result = asyncio.run(WeatherAgent().get_weather("Deqing", coordinates="119.954218,30.527567"))

    assert result.source == "amap"
    assert result.condition == "rainy"
    assert result.temperature_c == 27

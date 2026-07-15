import httpx

from app.agents.places import PlaceCandidate
from app.agents.routes import AMapRouteAgent


def test_route_parser_accepts_numeric_strings_and_chooses_fastest_transit_option():
    fact = AMapRouteAgent().parse_route("public transit", {"status": "1", "route": {"transits": [{"duration": "900", "distance": "2100"}, {"duration": "700", "distance": "2500"}]}})
    assert fact is not None
    assert fact.duration_minutes == 12
    assert fact.distance_km == 2.5
    assert fact.mode == "transit"


def test_route_parser_rejects_successful_response_without_complete_route():
    assert AMapRouteAgent().parse_route("walking", {"status": "1", "route": {"paths": [{}]}}) is None


def test_route_cache_and_top_k_limit_prevent_extra_provider_calls(monkeypatch):
    agent = AMapRouteAgent()
    calls = 0
    def request(*args, **kwargs):
        nonlocal calls
        calls += 1
        return {"status": "1", "route": {"paths": [{"duration": "600", "distance": "800"}]}}
    monkeypatch.setattr(agent, "_request_route", request)
    places = [PlaceCandidate(f"P{i}", "cafe", 1, 10, 4.0, True, latitude=31.2 + i, longitude=121.4 + i) for i in range(4)]
    enriched = agent.enrich("121.47,31.23", places, "walking")
    agent.enrich("121.47,31.23", enriched, "walking")
    assert calls == 3
    assert enriched[0].route_source == "amap"
    assert enriched[3].route_source == "estimate"


def test_route_timeout_uses_estimate(monkeypatch):
    agent = AMapRouteAgent()
    agent._cache.clear()
    monkeypatch.setattr(agent, "_request_route", lambda *args, **kwargs: (_ for _ in ()).throw(httpx.TimeoutException("slow")))
    place = PlaceCandidate("P", "cafe", 1.2, 15, 4.0, True, latitude=31.2, longitude=121.4)
    result = agent.enrich("121.47,31.23", [place], "walking")[0]
    assert result.route_source == "estimate"
    assert result.walking_minutes == 15

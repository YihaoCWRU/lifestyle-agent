from app.agents.places import PlacesAgent
from app.agents.planner import PlannerAgent
from app.models import PreferenceWeights, UserProfile

def test_planner_creates_weather_aware_plan():
    profile = UserProfile(user_id="user-1", transportation_preference="walking", max_walking_minutes=20)
    weights = PreferenceWeights(user_id="user-1")
    context = {
        "location": "Cleveland",
        "energy_level": "low",
        "intent": "relax and eat local food",
        "calendar": {"available_slots": [{"start": "15:00", "end": "17:30", "duration_minutes": 150}]},
        "weather": {"condition": "rainy", "temperature_c": 12, "outdoor_suitability": "low", "recommendation": "prefer indoor"},
    }
    candidates = PlacesAgent().search("Cleveland", profile, "low", context["intent"])
    plan, match_rate = PlannerAgent().create_plan(profile, weights, context, candidates)
    assert plan["location"]
    assert plan["walking_minutes"] <= 20
    assert match_rate >= 0.75


def test_planner_returns_chinese_copy_for_chinese_locale():
    profile = UserProfile(user_id="user-zh", transportation_preference="walking", max_walking_minutes=20)
    weights = PreferenceWeights(user_id="user-zh")
    context = {"location": "上海", "energy_level": "low", "intent": "喝咖啡", "locale": "zh", "calendar": {"available_slots": [{"start": "15:00", "end": "17:00", "duration_minutes": 120}]}, "weather": {"condition": "rainy", "temperature_c": 12, "outdoor_suitability": "low", "recommendation": "优先室内活动"}}
    plan, _ = PlannerAgent().create_plan(profile, weights, context, [PlacesAgent()._mock_search("上海", profile, "low", "咖啡")[0]])
    assert "计划" in plan["title"]
    assert "上海" in plan["activity"]

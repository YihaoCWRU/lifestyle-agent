from app.agents.feedback import HermesOptimizer
from app.agents.hermes_llm import DeepSeekHermesReflector
from app.models import PreferenceWeights, UserProfile


def test_hermes_sanitizes_json_tags_and_rationale():
    result = DeepSeekHermesReflector().sanitize({"tags": ["distance_too_far", "distance_too_far", "not_allowed", "too_crowded", "weather_mismatch", "energy_mismatch", "too_expensive"], "rationale": "x" * 300})
    assert result.tags == ["distance_too_far", "too_crowded", "weather_mismatch", "energy_mismatch", "too_expensive"]
    assert len(result.rationale) == 240


def test_identical_reflection_and_fallback_tags_have_identical_optimizer_result():
    first_profile = UserProfile(user_id="first", max_distance_km=3.0, max_walking_minutes=25)
    second_profile = UserProfile(user_id="second", max_distance_km=3.0, max_walking_minutes=25)
    first_weights = PreferenceWeights(user_id="first")
    second_weights = PreferenceWeights(user_id="second")
    tags = ["distance_too_far", "too_crowded"]
    HermesOptimizer().update(first_profile, first_weights, tags, "too far and crowded")
    HermesOptimizer().update(second_profile, second_weights, tags, "too far and crowded")
    assert first_profile.max_walking_minutes == second_profile.max_walking_minutes
    assert first_profile.avoid_preferences == second_profile.avoid_preferences
    assert first_weights.distance_weight == second_weights.distance_weight

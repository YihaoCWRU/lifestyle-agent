from app.agents.feedback import FeedbackAgent, HermesOptimizer
from app.models import PreferenceWeights, UserProfile

def test_feedback_classification_extracts_distance_and_energy_tags():
    tags = FeedbackAgent().classify("Too far and too tiring today", rating=2, accepted=False)
    assert "distance_too_far" in tags
    assert "energy_mismatch" in tags
    assert "low_satisfaction" in tags


def test_feedback_classification_understands_chinese_distance_feedback():
    tags = FeedbackAgent().classify("地点太远，步行太久了", rating=2, accepted=False)
    assert "distance_too_far" in tags

def test_hermes_reduces_walking_after_distance_feedback():
    profile = UserProfile(user_id="user-1", max_distance_km=3.0, max_walking_minutes=25)
    weights = PreferenceWeights(user_id="user-1")
    summary = HermesOptimizer().update(profile, weights, ["distance_too_far"], "too far")
    assert profile.max_distance_km == 2.6
    assert profile.max_walking_minutes == 20
    assert "walking distance" in summary


def test_hermes_returns_chinese_summary_for_chinese_locale():
    profile = UserProfile(user_id="user-zh", max_distance_km=3.0, max_walking_minutes=25)
    weights = PreferenceWeights(user_id="user-zh")
    summary = HermesOptimizer().update(profile, weights, ["distance_too_far"], "太远了", locale="zh")

    assert "步行" in summary

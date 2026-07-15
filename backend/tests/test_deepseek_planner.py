import pytest

from app.agents.deepseek_planner import DeepSeekPlannerEnhancer
from app.core.config import settings
from app.models import UserProfile


class FakeResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return {
            "choices": [
                {
                    "message": {
                        "content": '{"title":"DeepSeek Plan","activity":"A refined activity.","reason":"A refined reason.","weather_adjustment":"Stay indoors.","alternatives":["Cafe","Museum"]}'
                    }
                }
            ]
        }


class FakeClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return None

    async def post(self, *args, **kwargs):
        return FakeResponse()


@pytest.mark.anyio
async def test_deepseek_enhancer_merges_json_response(monkeypatch):
    monkeypatch.setattr(settings, "deepseek_api_key", "test-key")
    monkeypatch.setattr("app.agents.deepseek_planner.httpx.AsyncClient", FakeClient)
    plan = {
        "title": "Rule Plan",
        "activity": "Rule activity",
        "reason": "Rule reason",
        "weather_adjustment": "Rule weather",
        "alternatives": [],
        "score": 0.8,
    }
    profile = UserProfile(user_id="user-1", transportation_preference="walking")
    result = await DeepSeekPlannerEnhancer().enhance_plan(plan, profile, {"location": "Cleveland"})
    assert result["planner_mode"] == "deepseek"
    assert result["title"] == "DeepSeek Plan"
    assert result["score"] == 0.8

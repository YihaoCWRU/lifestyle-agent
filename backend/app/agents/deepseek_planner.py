import json
from typing import Any

import httpx

from app.core.config import settings
from app.models import UserProfile

class DeepSeekPlannerEnhancer:
    async def enhance_plan(self, plan: dict[str, Any], profile: UserProfile, context: dict[str, Any]) -> dict[str, Any]:
        if not settings.deepseek_api_key:
            return {**plan, "planner_mode": "rules"}

        payload = {
            "model": settings.deepseek_model,
            "messages": [
                {
                    "role": "system",
                    "content": "You refine lifestyle plans. Return only compact JSON and never mention API keys.",
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "task": "Rewrite this rule-generated lifestyle plan into a more natural, personalized daily plan while preserving all factual constraints.",
                            "output_language": "Chinese" if context.get("locale") == "zh" else "English",
                            "required_json_fields": ["title", "activity", "reason", "weather_adjustment", "alternatives"],
                            "local_plan": plan,
                            "context": context,
                            "profile": {
                                "transportation_preference": profile.transportation_preference,
                                "preferred_time_of_day": profile.preferred_time_of_day,
                                "energy_preference": profile.energy_preference,
                                "food_preferences": profile.food_preferences,
                                "activity_preferences": profile.activity_preferences,
                                "avoid_preferences": profile.avoid_preferences,
                                "max_distance_km": profile.max_distance_km,
                                "max_walking_minutes": profile.max_walking_minutes,
                            },
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            "temperature": 0.5,
            "response_format": {"type": "json_object"},
        }

        try:
            async with httpx.AsyncClient(timeout=settings.deepseek_timeout_seconds) as client:
                response = await client.post(
                    f"{settings.deepseek_base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {settings.deepseek_api_key}"},
                    json=payload,
                )
                response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            refined = json.loads(content)
        except (httpx.HTTPError, KeyError, IndexError, TypeError, json.JSONDecodeError):
            return {**plan, "planner_mode": "rules_fallback"}

        merged = {**plan}
        for key in ["title", "activity", "reason", "weather_adjustment"]:
            if isinstance(refined.get(key), str) and refined[key].strip():
                merged[key] = refined[key].strip()
        if isinstance(refined.get("alternatives"), list):
            merged["alternatives"] = [str(item) for item in refined["alternatives"][:3]]
        merged["planner_mode"] = "deepseek"
        return merged

import json
from dataclasses import dataclass

import httpx

from app.core.config import settings

HERMES_TAXONOMY = {
    "distance_too_far", "energy_mismatch", "weather_mismatch", "too_expensive", "too_crowded",
    "positive_preference_signal", "low_satisfaction", "successful_plan",
}


@dataclass(frozen=True)
class HermesReflection:
    tags: list[str]
    rationale: str
    source: str


class DeepSeekHermesReflector:
    def sanitize(self, value: object) -> HermesReflection:
        payload = value if isinstance(value, dict) else {}
        tags = payload.get("tags") if isinstance(payload.get("tags"), list) else []
        clean_tags: list[str] = []
        for tag in tags:
            if isinstance(tag, str) and tag in HERMES_TAXONOMY and tag not in clean_tags:
                clean_tags.append(tag)
            if len(clean_tags) == 5:
                break
        rationale = payload.get("rationale") if isinstance(payload.get("rationale"), str) else ""
        return HermesReflection(tags=clean_tags, rationale=rationale.strip()[:240], source="deepseek" if clean_tags else "rules_fallback")

    def reflect(self, comment: str | None, rating: int, accepted: bool) -> HermesReflection:
        if not settings.deepseek_api_key:
            return HermesReflection([], "", "rules")
        payload = {
            "model": settings.deepseek_model,
            "messages": [
                {"role": "system", "content": "Return JSON only with tags and rationale. Tags must be selected from: " + ", ".join(sorted(HERMES_TAXONOMY))},
                {"role": "user", "content": json.dumps({"comment": comment or "", "rating": rating, "accepted": accepted})},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0,
        }
        try:
            with httpx.Client(timeout=settings.deepseek_timeout_seconds) as client:
                response = client.post(f"{settings.deepseek_base_url.rstrip('/')}/chat/completions", headers={"Authorization": f"Bearer {settings.deepseek_api_key}"}, json=payload)
                response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            return self.sanitize(json.loads(content))
        except (httpx.HTTPError, KeyError, IndexError, TypeError, json.JSONDecodeError):
            return HermesReflection([], "", "rules_fallback")

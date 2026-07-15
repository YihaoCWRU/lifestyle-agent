from app.models import PreferenceWeights, UserProfile

WEIGHT_DEFAULTS = {
    "distance_weight": 0.18,
    "calendar_fit_weight": 0.18,
    "weather_weight": 0.18,
    "energy_match_weight": 0.18,
    "transportation_weight": 0.14,
    "food_preference_weight": 0.09,
    "novelty_weight": 0.05,
}

def _add_unique(values: list[str] | None, item: str) -> list[str]:
    current = values or []
    return current if item in current else [*current, item]

class FeedbackAgent:
    def classify(self, comment: str | None, rating: int, accepted: bool) -> list[str]:
        text = (comment or "").lower()
        tags: list[str] = []
        if any(word in text for word in ["far", "distance", "long walk", "too much walking", "太远", "步行太久", "走太多"]):
            tags.append("distance_too_far")
        if any(word in text for word in ["tired", "tiring", "energy", "exhausted", "太累", "疲惫", "没精力"]):
            tags.append("energy_mismatch")
        if any(word in text for word in ["rain", "weather", "cold", "hot", "下雨", "天气", "太冷", "太热"]):
            tags.append("weather_mismatch")
        if any(word in text for word in ["expensive", "cost", "太贵", "价格高"]):
            tags.append("too_expensive")
        if any(word in text for word in ["crowded", "busy", "拥挤", "人多"]):
            tags.append("too_crowded")
        if any(word in text for word in ["local food", "market", "cafe", "coffee", "museum", "本地美食", "市集", "咖啡", "博物馆"]):
            tags.append("positive_preference_signal")
        if rating <= 2 and not accepted:
            tags.append("low_satisfaction")
        if accepted and rating >= 4:
            tags.append("successful_plan")
        return sorted(set(tags))

class HermesOptimizer:
    def update(self, profile: UserProfile, weights: PreferenceWeights, tags: list[str], comment: str | None, locale: str = "en") -> str:
        updates: list[str] = []
        zh = locale == "zh"
        text = (comment or "").lower()
        if "distance_too_far" in tags:
            current_distance = profile.max_distance_km if profile.max_distance_km is not None else 3.0
            current_walk = profile.max_walking_minutes if profile.max_walking_minutes is not None else 25
            profile.max_distance_km = max(0.8, round(current_distance - 0.4, 1))
            profile.max_walking_minutes = max(10, current_walk - 5)
            weights.distance_weight = min(0.35, (weights.distance_weight or 0.18) + 0.04)
            updates.append("已缩短偏好步行距离") if zh else updates.append("reduced preferred walking distance")
        if "energy_mismatch" in tags:
            profile.energy_preference = "low"
            weights.energy_match_weight = min(0.35, (weights.energy_match_weight or 0.18) + 0.04)
            updates.append("已提高精力匹配优先级") if zh else updates.append("increased energy-fit priority")
        if "weather_mismatch" in tags:
            weights.weather_weight = min(0.35, (weights.weather_weight or 0.18) + 0.04)
            updates.append("已提高天气适宜度优先级") if zh else updates.append("increased weather suitability priority")
        if "too_crowded" in tags:
            profile.avoid_preferences = _add_unique(profile.avoid_preferences, "crowded places")
            updates.append("已将拥挤场所加入避开列表") if zh else updates.append("added crowded places to avoid list")
        if "too_expensive" in tags:
            profile.avoid_preferences = _add_unique(profile.avoid_preferences, "expensive restaurants")
            updates.append("已将高价餐厅加入避开列表") if zh else updates.append("added expensive restaurants to avoid list")
        if "local food" in text or "market" in text:
            profile.food_preferences = _add_unique(profile.food_preferences, "local food")
            profile.activity_preferences = _add_unique(profile.activity_preferences, "local markets")
            updates.append("已强化本地美食偏好") if zh else updates.append("reinforced local food preference")
        if "cafe" in text or "coffee" in text:
            profile.activity_preferences = _add_unique(profile.activity_preferences, "cafes")
            updates.append("已强化咖啡馆偏好") if zh else updates.append("reinforced cafe preference")
        self._normalize(weights)
        return "; ".join(updates) if updates else ("已记录反馈，当前偏好策略保持稳定。" if zh else "Stored feedback and kept current preference strategy stable.")

    def _normalize(self, weights: PreferenceWeights) -> None:
        keys = list(WEIGHT_DEFAULTS.keys())
        total = sum(float(getattr(weights, key) or WEIGHT_DEFAULTS[key]) for key in keys)
        for key in keys:
            setattr(weights, key, round(float(getattr(weights, key) or WEIGHT_DEFAULTS[key]) / total, 3))

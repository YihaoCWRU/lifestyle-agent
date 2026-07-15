from app.agents.places import PlaceCandidate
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

def _weight(weights: PreferenceWeights, key: str) -> float:
    return float(getattr(weights, key) or WEIGHT_DEFAULTS[key])

def score_candidate(place: PlaceCandidate, profile: UserProfile, weights: PreferenceWeights, weather_suitability: str, energy_level: str) -> float:
    max_walking = profile.max_walking_minutes if profile.max_walking_minutes is not None else 25
    transport = profile.transportation_preference or "walking"
    distance_score = max(0, 1 - (place.walking_minutes / max(max_walking, 1)))
    weather_score = 1 if weather_suitability == "high" or place.indoor else 0.45
    energy_score = 1 if energy_level != "low" or place.walking_minutes <= max_walking else 0.35
    transport_score = 1 if transport == "walking" and place.walking_minutes <= max_walking else 0.65
    food_score = 1 if place.category in {"food", "cafe"} and (profile.food_preferences or []) else 0.55
    novelty_score = min(place.rating / 5, 1)
    return round(
        distance_score * _weight(weights, "distance_weight")
        + _weight(weights, "calendar_fit_weight")
        + weather_score * _weight(weights, "weather_weight")
        + energy_score * _weight(weights, "energy_match_weight")
        + transport_score * _weight(weights, "transportation_weight")
        + food_score * _weight(weights, "food_preference_weight")
        + novelty_score * _weight(weights, "novelty_weight"),
        3,
    )

class PlannerAgent:
    def rank_candidates(self, profile: UserProfile, weights: PreferenceWeights, context: dict, candidates: list[PlaceCandidate]) -> list[PlaceCandidate]:
        weather = context["weather"]
        return [place for _, place in sorted(
            [(score_candidate(place, profile, weights, weather["outdoor_suitability"], context["energy_level"]), place) for place in candidates],
            key=lambda item: item[0],
            reverse=True,
        )]

    def create_plan(self, profile: UserProfile, weights: PreferenceWeights, context: dict, candidates: list[PlaceCandidate]) -> tuple[dict, float]:
        if not candidates:
            raise ValueError("No suitable place candidates found")
        max_walking = profile.max_walking_minutes if profile.max_walking_minutes is not None else 25
        transport = profile.transportation_preference or "walking"
        preferred_time = profile.preferred_time_of_day or "afternoon"
        weather = context["weather"]
        scored = sorted(
            [(score_candidate(place, profile, weights, weather["outdoor_suitability"], context["energy_level"]), place) for place in candidates],
            key=lambda item: item[0],
            reverse=True,
        )
        best_score, best = scored[0]
        alternatives = [place.name for _, place in scored[1:4]]
        slot = context["calendar"]["available_slots"][0]
        title_prefix = "Relaxing" if context["energy_level"] == "low" else "Personalized"
        chinese = context.get("locale") == "zh"
        plan = {
            "title": f"{'轻松计划' if context['energy_level'] == 'low' else '个性化计划'}：{best.name}" if chinese else f"{title_prefix} {best.name}",
            "schedule": f"{slot['start']} - {slot['end']}",
            "activity": f"前往{context['location']}的{best.name}，进行以{best.category}为主的活动。" if chinese else f"Visit {best.name} in {context['location']} for a {best.category} focused outing.",
            "location": best.name,
            "address": best.address,
            "latitude": best.latitude,
            "longitude": best.longitude,
            "maps_url": best.maps_url,
            "place_source": best.source,
            "transportation": transport,
            "estimated_duration_minutes": min(slot["duration_minutes"], 120),
            "distance_km": best.distance_km,
            "walking_minutes": best.walking_minutes,
            "route_mode": best.route_mode or transport,
            "route_duration_minutes": best.route_duration_minutes or best.walking_minutes,
            "route_source": best.route_source,
            "place_rating": best.rating,
            "weather_adjustment": weather["recommendation"],
            "weather_condition": weather["condition"],
            "temperature_c": weather["temperature_c"],
            "weather_source": weather.get("source", "unknown"),
            "reason": f"符合你的{transport}出行偏好、{preferred_time}时间习惯、{context['energy_level']}精力状态和当前{weather['condition']}天气。" if chinese else f"Matches your {transport} preference, {preferred_time} habit, {context['energy_level']} energy level, and current {weather['condition']} weather.",
            "alternatives": alternatives,
            "score": best_score,
        }
        checks = [
            best.walking_minutes <= max_walking,
            plan["transportation"] == transport,
            weather["outdoor_suitability"] == "high" or best.indoor,
            context["energy_level"] == (profile.energy_preference or "medium") or context["energy_level"] in {"low", "medium", "high"},
        ]
        return plan, round(sum(checks) / len(checks), 2)

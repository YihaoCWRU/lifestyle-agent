from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class BusyBlock(BaseModel):
    start: str
    end: str
    title: str | None = Field(default=None, max_length=120)


class LoginRequest(BaseModel):
    email_or_username: str = Field(min_length=2, max_length=120)


class LoginResponse(BaseModel):
    user_id: str
    profile_loaded: bool


class PlanRequest(BaseModel):
    user_id: str
    location: str = "Cleveland"
    energy_level: str = "medium"
    manual_intent: str | None = None
    available_start: str = "15:00"
    available_end: str = "17:30"
    transportation: str | None = None
    weather_condition: str | None = None
    origin_coordinates: str | None = Field(default=None, pattern=r"^-?\d+(\.\d+)?,-?\d+(\.\d+)?$")
    locale: Literal["en", "zh"] = "en"
    busy_blocks: list[BusyBlock] = Field(default_factory=list, max_length=20)


class CustomPlanRequest(BaseModel):
    user_id: str
    location: str = "Cleveland"
    intent: str
    energy_level: str = "medium"
    available_start: str = "15:00"
    available_end: str = "17:30"
    transportation: str | None = None
    weather_condition: str | None = None
    origin_coordinates: str | None = Field(default=None, pattern=r"^-?\d+(\.\d+)?,-?\d+(\.\d+)?$")
    locale: Literal["en", "zh"] = "en"
    busy_blocks: list[BusyBlock] = Field(default_factory=list, max_length=20)


class PlanResponse(BaseModel):
    plan_id: str
    plan: dict
    preference_match_rate: float


class FeedbackRequest(BaseModel):
    user_id: str
    feedback_id: str = Field(min_length=8, max_length=100)
    plan_id: str | None = None
    rating: int = Field(ge=1, le=5)
    accepted: bool = False
    modified: bool = False
    comment: str | None = None
    locale: Literal["en", "zh"] = "en"


class FeedbackResponse(BaseModel):
    feedback_saved: bool
    profile_updated: bool
    updated_learning_summary: str
    tags: list[str]
    duplicate: bool = False
    model_suggestion: dict = Field(default_factory=dict)
    final_modifications: list[str] = Field(default_factory=list)


class BehaviorEventRequest(BaseModel):
    user_id: str
    event_id: str = Field(min_length=8, max_length=100)
    plan_id: str | None = None
    event_type: Literal["place_clicked", "route_modified", "plan_ended_early", "category_selected", "transport_changed", "recommendation_ignored"]
    place_category: str | None = Field(default=None, max_length=80)
    from_transport: str | None = Field(default=None, max_length=40)
    to_transport: str | None = Field(default=None, max_length=40)
    occurred_at: datetime | None = None


class BehaviorEventResponse(BaseModel):
    recorded: bool
    duplicate: bool
    tags: list[str] = Field(default_factory=list)
    updated_learning_summary: str = ""


class MetricsResponse(BaseModel):
    average_rating: float
    preference_match_rate: float
    feedback_adoption_rate: float
    plan_acceptance_rate: float


class ProfileResponse(BaseModel):
    transportation_preference: str
    preferred_time_of_day: str
    energy_preference: str
    food_preferences: list[str]
    activity_preferences: list[str]
    avoid_preferences: list[str]
    max_distance_km: float
    max_walking_minutes: int

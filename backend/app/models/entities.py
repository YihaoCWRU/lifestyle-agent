from datetime import date, datetime
from uuid import uuid4
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON
from app.db.session import Base

def new_id() -> str:
    return str(uuid4())

class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    email_or_username: Mapped[str] = mapped_column(String, unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    profile: Mapped["UserProfile"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    weights: Mapped["PreferenceWeights"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")

class UserProfile(Base):
    __tablename__ = "user_profiles"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), unique=True, index=True)
    transportation_preference: Mapped[str] = mapped_column(String, default="walking")
    preferred_time_of_day: Mapped[str] = mapped_column(String, default="afternoon")
    energy_preference: Mapped[str] = mapped_column(String, default="medium")
    food_preferences: Mapped[list[str]] = mapped_column(JSON, default=lambda: ["local food", "casual dining"])
    activity_preferences: Mapped[list[str]] = mapped_column(JSON, default=lambda: ["city walk", "cafes", "small museums"])
    avoid_preferences: Mapped[list[str]] = mapped_column(JSON, default=lambda: ["crowded places", "long-distance travel"])
    max_distance_km: Mapped[float] = mapped_column(Float, default=3.0)
    max_walking_minutes: Mapped[int] = mapped_column(Integer, default=25)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    user: Mapped[User] = relationship(back_populates="profile")

class PreferenceWeights(Base):
    __tablename__ = "preference_weights"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), unique=True, index=True)
    distance_weight: Mapped[float] = mapped_column(Float, default=0.18)
    calendar_fit_weight: Mapped[float] = mapped_column(Float, default=0.18)
    weather_weight: Mapped[float] = mapped_column(Float, default=0.18)
    energy_match_weight: Mapped[float] = mapped_column(Float, default=0.18)
    transportation_weight: Mapped[float] = mapped_column(Float, default=0.14)
    food_preference_weight: Mapped[float] = mapped_column(Float, default=0.09)
    novelty_weight: Mapped[float] = mapped_column(Float, default=0.05)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    user: Mapped[User] = relationship(back_populates="weights")

class Plan(Base):
    __tablename__ = "plans"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    plan_date: Mapped[date] = mapped_column(Date, default=date.today)
    input_context: Mapped[dict] = mapped_column(JSON)
    generated_plan: Mapped[dict] = mapped_column(JSON)
    planner_reasoning_summary: Mapped[str] = mapped_column(Text)
    preference_match_rate: Mapped[float] = mapped_column(Float, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Feedback(Base):
    __tablename__ = "feedback"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    feedback_id: Mapped[str] = mapped_column(String, nullable=False)
    plan_id: Mapped[str | None] = mapped_column(ForeignKey("plans.id"), nullable=True)
    rating: Mapped[int] = mapped_column(Integer)
    accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    modified: Mapped[bool] = mapped_column(Boolean, default=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    feedback_tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    model_suggestion: Mapped[dict] = mapped_column(JSON, default=dict)
    final_modifications: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("user_id", "feedback_id", name="uq_feedback_user_feedback_id"),)

class BehaviorEvent(Base):
    __tablename__ = "behavior_events"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    event_id: Mapped[str] = mapped_column(String, nullable=False)
    plan_id: Mapped[str | None] = mapped_column(ForeignKey("plans.id"), nullable=True)
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    learning_tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    learning_applied: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("user_id", "event_id", name="uq_behavior_event_user_event_id"),)

class EvaluationMetric(Base):
    __tablename__ = "evaluation_metrics"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    date: Mapped[date] = mapped_column(Date, default=date.today)
    average_rating: Mapped[float] = mapped_column(Float, default=0)
    preference_match_rate: Mapped[float] = mapped_column(Float, default=0)
    feedback_adoption_rate: Mapped[float] = mapped_column(Float, default=0)
    plan_acceptance_rate: Mapped[float] = mapped_column(Float, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

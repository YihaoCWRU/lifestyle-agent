from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.behavior import BehaviorSignalAggregator
from app.agents.calendar import CalendarAgent
from app.agents.deepseek_planner import DeepSeekPlannerEnhancer
from app.agents.feedback import FeedbackAgent, HermesOptimizer
from app.agents.hermes_llm import DeepSeekHermesReflector
from app.agents.places import PlacesAgent
from app.agents.planner import PlannerAgent
from app.agents.routes import AMapRouteAgent
from app.agents.weather import WeatherAgent
from app.models import BehaviorEvent, EvaluationMetric, Feedback, Plan, PreferenceWeights, UserProfile


class LifestylePlanningService:
    def __init__(self) -> None:
        self.calendar = CalendarAgent()
        self.weather = WeatherAgent()
        self.places = PlacesAgent()
        self.planner = PlannerAgent()
        self.routes = AMapRouteAgent()
        self.feedback = FeedbackAgent()
        self.hermes = HermesOptimizer()
        self.hermes_llm = DeepSeekHermesReflector()
        self.behavior = BehaviorSignalAggregator()
        self.llm_planner = DeepSeekPlannerEnhancer()

    async def generate_plan(self, db: Session, request) -> Plan:
        profile = db.scalar(select(UserProfile).where(UserProfile.user_id == request.user_id))
        weights = db.scalar(select(PreferenceWeights).where(PreferenceWeights.user_id == request.user_id))
        if not profile or not weights:
            raise ValueError("User profile is missing")
        if getattr(request, "transportation", None):
            profile.transportation_preference = request.transportation
        blocks = [block.model_dump() if hasattr(block, "model_dump") else block for block in getattr(request, "busy_blocks", [])]
        calendar = self.calendar.get_availability(request.available_start, request.available_end, blocks)
        coordinates = getattr(request, "origin_coordinates", None) or self.places.resolve_coordinates(request.location)
        weather = await self.weather.get_weather(request.location, getattr(request, "weather_condition", None), coordinates)
        intent = getattr(request, "manual_intent", None) or getattr(request, "intent", None)
        candidates = self.places.search(request.location, profile, weather.outdoor_suitability, intent, coordinates)
        context = {"location": request.location, "energy_level": request.energy_level, "intent": intent, "locale": getattr(request, "locale", "en"), "calendar": calendar.__dict__, "weather": weather.__dict__}
        ranked = self.planner.rank_candidates(profile, weights, context, candidates)
        self.routes.enrich(coordinates, ranked, profile.transportation_preference or "walking")
        plan_data, match_rate = self.planner.create_plan(profile, weights, context, ranked)
        plan_data = await self.llm_planner.enhance_plan(plan_data, profile, context)
        plan = Plan(user_id=request.user_id, plan_date=date.today(), input_context=context, generated_plan=plan_data, planner_reasoning_summary=plan_data["reason"], preference_match_rate=match_rate)
        db.add(plan)
        db.commit()
        db.refresh(plan)
        return plan

    def submit_feedback(self, db: Session, request) -> dict:
        existing = db.scalar(select(Feedback).where(Feedback.user_id == request.user_id, Feedback.feedback_id == request.feedback_id))
        if existing:
            return {"tags": existing.feedback_tags, "summary": "; ".join(existing.final_modifications) or "Feedback already applied.", "duplicate": True, "model_suggestion": existing.model_suggestion or {}, "final_modifications": existing.final_modifications or []}
        reflection = self.hermes_llm.reflect(request.comment, request.rating, request.accepted)
        tags = reflection.tags or self.feedback.classify(request.comment, request.rating, request.accepted)
        feedback = Feedback(user_id=request.user_id, feedback_id=request.feedback_id, plan_id=request.plan_id, rating=request.rating, accepted=request.accepted, modified=request.modified, rejection_reason=request.comment, feedback_tags=tags, model_suggestion={"tags": reflection.tags, "rationale": reflection.rationale, "source": reflection.source})
        db.add(feedback)
        profile = db.scalar(select(UserProfile).where(UserProfile.user_id == request.user_id))
        weights = db.scalar(select(PreferenceWeights).where(PreferenceWeights.user_id == request.user_id))
        if not profile or not weights:
            raise ValueError("User profile is missing")
        summary = self.hermes.update(profile, weights, tags, request.comment, getattr(request, "locale", "en"))
        modifications = [] if summary.startswith("Stored feedback") else summary.split("; ")
        feedback.final_modifications = modifications
        db.flush()
        self.recalculate_metrics(db, request.user_id)
        db.commit()
        return {"tags": tags, "summary": summary, "duplicate": False, "model_suggestion": feedback.model_suggestion, "final_modifications": modifications}

    def record_behavior(self, db: Session, request) -> dict:
        existing = db.scalar(select(BehaviorEvent).where(BehaviorEvent.user_id == request.user_id, BehaviorEvent.event_id == request.event_id))
        if existing:
            return {"recorded": True, "duplicate": True, "tags": existing.learning_tags or [], "summary": "Behavior event already processed."}
        payload = {"place_category": request.place_category, "from_transport": request.from_transport, "to_transport": request.to_transport}
        event = BehaviorEvent(user_id=request.user_id, event_id=request.event_id, plan_id=request.plan_id, event_type=request.event_type, payload=payload)
        db.add(event)
        db.flush()
        cutoff = datetime.now(timezone.utc) - timedelta(days=30)
        events = list(db.scalars(select(BehaviorEvent).where(BehaviorEvent.user_id == request.user_id, BehaviorEvent.event_type == request.event_type)))
        recurring = sum(1 for item in events if item.created_at is None or item.created_at.replace(tzinfo=timezone.utc) >= cutoff)
        tags = self.behavior.derive(request.event_type, request.place_category, request.from_transport, request.to_transport, recurring)
        event.learning_tags = tags
        profile = db.scalar(select(UserProfile).where(UserProfile.user_id == request.user_id))
        weights = db.scalar(select(PreferenceWeights).where(PreferenceWeights.user_id == request.user_id))
        summary = "Stored behavior signal; waiting for stronger evidence."
        if tags and profile and weights:
            summary = self.hermes.update(profile, weights, tags, request.place_category)
            event.learning_applied = True
        db.commit()
        return {"recorded": True, "duplicate": False, "tags": tags, "summary": summary}

    def recalculate_metrics(self, db: Session, user_id: str) -> EvaluationMetric:
        feedback_rows = list(db.scalars(select(Feedback).where(Feedback.user_id == user_id)))
        plan_rows = list(db.scalars(select(Plan).where(Plan.user_id == user_id)))
        average_rating = sum(row.rating for row in feedback_rows) / len(feedback_rows) if feedback_rows else 0
        acceptance_rate = sum(1 for row in feedback_rows if row.accepted) / len(feedback_rows) if feedback_rows else 0
        preference_match_rate = sum(row.preference_match_rate for row in plan_rows) / len(plan_rows) if plan_rows else 0
        tagged = sum(1 for row in feedback_rows if row.feedback_tags)
        adopted = sum(1 for row in feedback_rows if (row.feedback_tags and row.rating >= 3) or row.accepted)
        metric = EvaluationMetric(user_id=user_id, date=date.today(), average_rating=round(average_rating, 2), preference_match_rate=round(preference_match_rate, 2), feedback_adoption_rate=round(adopted / tagged, 2) if tagged else 0, plan_acceptance_rate=round(acceptance_rate, 2))
        db.add(metric)
        return metric

    def get_metrics(self, db: Session, user_id: str) -> EvaluationMetric:
        metric = db.scalar(select(EvaluationMetric).where(EvaluationMetric.user_id == user_id).order_by(EvaluationMetric.created_at.desc()))
        return metric if metric else self.recalculate_metrics(db, user_id)

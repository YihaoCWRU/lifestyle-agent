from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import UserProfile
from app.schemas.api import BehaviorEventRequest, BehaviorEventResponse, CustomPlanRequest, FeedbackRequest, FeedbackResponse, LoginRequest, LoginResponse, MetricsResponse, PlanRequest, PlanResponse, ProfileResponse
from app.services.planning import LifestylePlanningService
from app.services.users import get_or_create_user, require_user

router = APIRouter()
service = LifestylePlanningService()

@router.post("/users/login", response_model=LoginResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    user, loaded = get_or_create_user(db, request.email_or_username)
    return LoginResponse(user_id=user.id, profile_loaded=loaded)

@router.get("/profiles/{user_id}", response_model=ProfileResponse)
def profile(user_id: str, db: Session = Depends(get_db)) -> UserProfile:
    require_user(db, user_id)
    row = db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
    if not row:
        raise HTTPException(status_code=404, detail="Profile not found")
    return row

@router.post("/plans/daily", response_model=PlanResponse)
async def daily_plan(request: PlanRequest, db: Session = Depends(get_db)) -> PlanResponse:
    try:
        require_user(db, request.user_id)
        plan = await service.generate_plan(db, request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return PlanResponse(plan_id=plan.id, plan=plan.generated_plan, preference_match_rate=plan.preference_match_rate)

@router.post("/plans/custom", response_model=PlanResponse)
async def custom_plan(request: CustomPlanRequest, db: Session = Depends(get_db)) -> PlanResponse:
    try:
        require_user(db, request.user_id)
        plan = await service.generate_plan(db, request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return PlanResponse(plan_id=plan.id, plan=plan.generated_plan, preference_match_rate=plan.preference_match_rate)

@router.post("/feedback", response_model=FeedbackResponse)
def feedback(request: FeedbackRequest, db: Session = Depends(get_db)) -> FeedbackResponse:
    try:
        require_user(db, request.user_id)
        result = service.submit_feedback(db, request)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FeedbackResponse(feedback_saved=True, profile_updated=True, updated_learning_summary=result["summary"], tags=result["tags"], duplicate=result["duplicate"], model_suggestion=result["model_suggestion"], final_modifications=result["final_modifications"])

@router.post("/behavior-events", response_model=BehaviorEventResponse)
def behavior_event(request: BehaviorEventRequest, db: Session = Depends(get_db)) -> BehaviorEventResponse:
    try:
        require_user(db, request.user_id)
        result = service.record_behavior(db, request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return BehaviorEventResponse(recorded=result["recorded"], duplicate=result["duplicate"], tags=result["tags"], updated_learning_summary=result["summary"])

@router.get("/metrics/{user_id}", response_model=MetricsResponse)
def metrics(user_id: str, db: Session = Depends(get_db)) -> MetricsResponse:
    try:
        require_user(db, user_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    metric = service.get_metrics(db, user_id)
    db.commit()
    return MetricsResponse(average_rating=metric.average_rating, preference_match_rate=metric.preference_match_rate, feedback_adoption_rate=metric.feedback_adoption_rate, plan_acceptance_rate=metric.plan_acceptance_rate)

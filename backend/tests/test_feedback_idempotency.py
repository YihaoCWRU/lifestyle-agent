from types import SimpleNamespace

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.session import Base
from app.models import Feedback, PreferenceWeights, User, UserProfile
from app.services.planning import LifestylePlanningService


def test_repeated_feedback_id_changes_profile_only_once():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    user = User(id="user-1", email_or_username="user@example.com")
    profile = UserProfile(user_id=user.id, max_distance_km=3.0, max_walking_minutes=25)
    weights = PreferenceWeights(user_id=user.id)
    session.add_all([user, profile, weights])
    session.commit()
    request = SimpleNamespace(user_id=user.id, feedback_id="feedback-123", plan_id=None, rating=1, accepted=False, modified=False, comment="too far")
    service = LifestylePlanningService()

    first = service.submit_feedback(session, request)
    first_distance = session.scalar(select(UserProfile.max_distance_km).where(UserProfile.user_id == user.id))
    second = service.submit_feedback(session, request)

    assert first["duplicate"] is False
    assert second["duplicate"] is True
    assert session.scalar(select(UserProfile.max_distance_km).where(UserProfile.user_id == user.id)) == first_distance
    assert len(list(session.scalars(select(Feedback)))) == 1


def test_repeated_behavior_event_id_is_recorded_once():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    user = User(id="user-2", email_or_username="behavior@example.com")
    session.add_all([user, UserProfile(user_id=user.id), PreferenceWeights(user_id=user.id)])
    session.commit()
    request = SimpleNamespace(user_id=user.id, event_id="event-123", plan_id=None, event_type="transport_changed", place_category=None, from_transport="walking", to_transport="taxi")
    service = LifestylePlanningService()

    first = service.record_behavior(session, request)
    second = service.record_behavior(session, request)

    assert first["duplicate"] is False
    assert second["duplicate"] is True

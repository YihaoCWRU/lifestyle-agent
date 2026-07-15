from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import PreferenceWeights, User, UserProfile

def get_or_create_user(db: Session, email_or_username: str) -> tuple[User, bool]:
    existing = db.scalar(select(User).where(User.email_or_username == email_or_username))
    if existing:
        return existing, True
    user = User(email_or_username=email_or_username)
    db.add(user)
    db.flush()
    db.add(UserProfile(user_id=user.id))
    db.add(PreferenceWeights(user_id=user.id))
    db.commit()
    db.refresh(user)
    return user, False

def require_user(db: Session, user_id: str) -> User:
    user = db.get(User, user_id)
    if not user:
        raise ValueError("User not found")
    return user

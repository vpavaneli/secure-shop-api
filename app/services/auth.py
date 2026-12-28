from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.security.passwords import hash_password, verify_password

DUMMY_HASH = hash_password("senha-falsa-so-para-igualar-o-tempo")

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def is_locked(user: User, now: datetime) -> bool:
    if user.locked_until is None:
        return False
    locked_until = user.locked_until
    if locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=timezone.utc)
    return locked_until > now


def authenticate_user(session: Session, email: str, password: str) -> User | None:
    user = session.scalar(select(User).where(User.email == email.lower()))

    if user is None:
        verify_password(password, DUMMY_HASH)
        return None

    now = datetime.now(timezone.utc)

    if is_locked(user, now):
        verify_password(password, DUMMY_HASH)
        return None

    if not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
            user.failed_login_attempts = 0
        session.commit()
        return None

    if not user.is_active:
        return None

    user.failed_login_attempts = 0
    user.locked_until = None
    session.commit()
    return user
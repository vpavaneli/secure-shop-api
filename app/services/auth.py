from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.security.passwords import hash_password, verify_password

DUMMY_HASH = hash_password("senha-falsa-so-para-igualar-o-tempo")


def authenticate_user(session: Session, email: str, password: str) -> User | None:
    user = session.scalar(select(User).where(User.email == email.lower()))

    if user is None:
        verify_password(password, DUMMY_HASH)
        return None

    if not verify_password(password, user.password_hash):
        return None

    if not user.is_active:
        return None

    return user
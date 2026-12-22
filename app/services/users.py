from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.schemas.user import UserCreate
from app.security.passwords import hash_password


class EmailAlreadyRegisteredError(Exception):
    pass


def create_user(session: Session, data: UserCreate) -> User:
    email = data.email.lower()

    existing_user = session.scalar(select(User).where(User.email == email))
    if existing_user:
        raise EmailAlreadyRegisteredError()

    user = User(
        email=email,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user
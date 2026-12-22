from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_session
from app.schemas.user import UserCreate, UserPublic
from app.services.users import EmailAlreadyRegisteredError, create_user

router = APIRouter(prefix="/v1/users", tags=["users"])

SessionDep = Annotated[Session, Depends(get_session)]


@router.post("", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def register_user(data: UserCreate, session: SessionDep):
    try:
        return create_user(session, data)
    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="E-mail já cadastrado.",
        )
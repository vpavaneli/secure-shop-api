from fastapi import APIRouter, HTTPException, status

from app.dependencies import CurrentUser, SessionDep
from app.schemas.user import UserCreate, UserPublic
from app.services.users import EmailAlreadyRegisteredError, create_user

router = APIRouter(prefix="/v1/users", tags=["users"])


@router.post("", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def register_user(data: UserCreate, session: SessionDep):
    try:
        return create_user(session, data)
    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="E-mail já cadastrado.",
        )


@router.get("/me", response_model=UserPublic)
def read_me(current_user: CurrentUser):
    return current_user
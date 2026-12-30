from fastapi import APIRouter, HTTPException, status

from app.dependencies import SessionDep, StaffUser
from app.schemas.category import CategoryCreate, CategoryPublic
from app.services.categories import (
    CategoryAlreadyExistsError,
    create_category,
    list_categories,
)

router = APIRouter(prefix="/v1/categories", tags=["categories"])


@router.get("", response_model=list[CategoryPublic])
def read_categories(session: SessionDep):
    return list_categories(session)


@router.post("", response_model=CategoryPublic, status_code=status.HTTP_201_CREATED)
def add_category(data: CategoryCreate, session: SessionDep, _: StaffUser):
    try:
        return create_category(session, data)
    except CategoryAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Categoria já existe.",
        )

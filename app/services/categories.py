from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Category
from app.schemas.category import CategoryCreate


class CategoryAlreadyExistsError(Exception):
    pass


def list_categories(session: Session) -> list[Category]:
    return list(session.scalars(select(Category).order_by(Category.name)))


def create_category(session: Session, data: CategoryCreate) -> Category:
    name = data.name.strip()

    existing = session.scalar(
        select(Category).where(func.lower(Category.name) == name.lower())
    )
    if existing:
        raise CategoryAlreadyExistsError()

    category = Category(name=name)
    session.add(category)
    session.commit()
    session.refresh(category)
    return category

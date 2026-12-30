from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Category, Product
from app.schemas.product import ProductCreate, ProductUpdate


class ProductNotFoundError(Exception):
    pass


class CategoryNotFoundError(Exception):
    pass


def list_products(
    session: Session,
    page: int,
    page_size: int,
    category_id: int | None = None,
    search: str | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
) -> tuple[list[Product], int]:
    query = select(Product).where(Product.is_active.is_(True))

    if category_id is not None:
        query = query.where(Product.category_id == category_id)
    search = search.strip() if search else None
    if search:
        query = query.where(Product.name.icontains(search, autoescape=True))
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)

    total = session.scalar(select(func.count()).select_from(query.subquery()))

    items = session.scalars(
        query.order_by(Product.id).offset((page - 1) * page_size).limit(page_size)
    )
    return list(items), total


def get_product(session: Session, product_id: int) -> Product:
    product = session.get(Product, product_id)
    if product is None or not product.is_active:
        raise ProductNotFoundError()
    return product


def _check_category_exists(session: Session, category_id: int) -> None:
    if session.get(Category, category_id) is None:
        raise CategoryNotFoundError()


def create_product(session: Session, data: ProductCreate) -> Product:
    _check_category_exists(session, data.category_id)

    product = Product(**data.model_dump())
    session.add(product)
    session.commit()
    session.refresh(product)
    return product


def update_product(session: Session, product_id: int, data: ProductUpdate) -> Product:
    product = get_product(session, product_id)
    changes = data.model_dump(exclude_unset=True)

    if "category_id" in changes:
        _check_category_exists(session, changes["category_id"])

    for field, value in changes.items():
        setattr(product, field, value)

    session.commit()
    session.refresh(product)
    return product


def deactivate_product(session: Session, product_id: int) -> None:
    product = get_product(session, product_id)
    product.is_active = False
    session.commit()

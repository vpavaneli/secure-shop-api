from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.dependencies import SessionDep, StaffUser
from app.schemas.product import ProductCreate, ProductPage, ProductPublic, ProductUpdate
from app.services.products import (
    CategoryNotFoundError,
    ProductNotFoundError,
    create_product,
    deactivate_product,
    get_product,
    list_products,
    update_product,
)

router = APIRouter(prefix="/v1/products", tags=["products"])

MAX_PAGE_SIZE = 100

product_not_found = HTTPException(
    status_code=status.HTTP_404_NOT_FOUND, detail="Produto não encontrado."
)
category_not_found = HTTPException(
    status_code=status.HTTP_404_NOT_FOUND, detail="Categoria não encontrada."
)


@router.get("", response_model=ProductPage)
def read_products(
    session: SessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = 20,
    category_id: int | None = None,
    search: Annotated[str | None, Query(max_length=100)] = None,
    min_price: Annotated[Decimal | None, Query(ge=0)] = None,
    max_price: Annotated[Decimal | None, Query(ge=0)] = None,
):
    items, total = list_products(
        session, page, page_size, category_id, search, min_price, max_price
    )
    return ProductPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/{product_id}", response_model=ProductPublic)
def read_product(product_id: int, session: SessionDep):
    try:
        return get_product(session, product_id)
    except ProductNotFoundError:
        raise product_not_found


@router.post("", response_model=ProductPublic, status_code=status.HTTP_201_CREATED)
def add_product(data: ProductCreate, session: SessionDep, _: StaffUser):
    try:
        return create_product(session, data)
    except CategoryNotFoundError:
        raise category_not_found


@router.patch("/{product_id}", response_model=ProductPublic)
def edit_product(
    product_id: int, data: ProductUpdate, session: SessionDep, _: StaffUser
):
    try:
        return update_product(session, product_id, data)
    except ProductNotFoundError:
        raise product_not_found
    except CategoryNotFoundError:
        raise category_not_found


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_product(product_id: int, session: SessionDep, _: StaffUser):
    try:
        deactivate_product(session, product_id)
    except ProductNotFoundError:
        raise product_not_found

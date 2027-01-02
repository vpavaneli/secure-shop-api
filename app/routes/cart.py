from fastapi import APIRouter, HTTPException, status

from app.dependencies import CurrentUser, SessionDep
from app.schemas.cart import CartItemAdd, CartItemUpdate, CartPublic
from app.services.cart import (
    CartItemNotFoundError,
    ItemLimitExceededError,
    NotEnoughStockError,
    ProductNotAvailableError,
    add_item,
    clear_cart,
    get_cart,
    remove_item,
    update_item,
)

# Nenhuma rota recebe id de usuário: o dono do carrinho vem sempre do token (BOLA).
router = APIRouter(prefix="/v1/cart", tags=["cart"])


# Cada erro do carrinho vira uma resposta HTTP com o código certo.
CART_ERRORS = {
    ProductNotAvailableError: (status.HTTP_404_NOT_FOUND, "Produto não encontrado."),
    CartItemNotFoundError: (status.HTTP_404_NOT_FOUND, "Item não está no carrinho."),
    NotEnoughStockError: (status.HTTP_409_CONFLICT, "Estoque insuficiente."),
    ItemLimitExceededError: (
        status.HTTP_409_CONFLICT,
        "Limite de 20 unidades por produto.",
    ),
}


def _to_http_error(error: Exception) -> HTTPException:
    status_code, detail = CART_ERRORS[type(error)]
    return HTTPException(status_code=status_code, detail=detail)


@router.get("", response_model=CartPublic)
def read_cart(current_user: CurrentUser, session: SessionDep):
    return get_cart(session, current_user)


@router.post("/items", response_model=CartPublic)
def add_to_cart(data: CartItemAdd, current_user: CurrentUser, session: SessionDep):
    try:
        return add_item(session, current_user, data.product_id, data.quantity)
    except tuple(CART_ERRORS) as error:
        raise _to_http_error(error)


@router.patch("/items/{product_id}", response_model=CartPublic)
def change_quantity(
    product_id: int,
    data: CartItemUpdate,
    current_user: CurrentUser,
    session: SessionDep,
):
    try:
        return update_item(session, current_user, product_id, data.quantity)
    except tuple(CART_ERRORS) as error:
        raise _to_http_error(error)


@router.delete("/items/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_cart(product_id: int, current_user: CurrentUser, session: SessionDep):
    try:
        remove_item(session, current_user, product_id)
    except tuple(CART_ERRORS) as error:
        raise _to_http_error(error)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def empty_cart(current_user: CurrentUser, session: SessionDep):
    clear_cart(session, current_user)

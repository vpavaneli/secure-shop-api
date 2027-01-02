from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import CartItem, Product, User
from app.schemas.cart import MAX_ITEM_QUANTITY, CartItemPublic, CartPublic


class ProductNotAvailableError(Exception):
    pass


class CartItemNotFoundError(Exception):
    pass


class NotEnoughStockError(Exception):
    pass


class ItemLimitExceededError(Exception):
    pass


def _get_active_product(session: Session, product_id: int) -> Product:
    product = session.get(Product, product_id)
    if product is None or not product.is_active:
        raise ProductNotAvailableError()
    return product


def _get_user_item(session: Session, user: User, product_id: int) -> CartItem:
    # O filtro por user_id é a proteção contra BOLA: só encontra itens do próprio usuário.
    item = session.scalar(
        select(CartItem).where(
            CartItem.user_id == user.id, CartItem.product_id == product_id
        )
    )
    if item is None:
        raise CartItemNotFoundError()
    return item


def _check_quantity(product: Product, quantity: int) -> None:
    if quantity > MAX_ITEM_QUANTITY:
        raise ItemLimitExceededError()
    if quantity > product.stock:
        raise NotEnoughStockError()


def get_cart(session: Session, user: User) -> CartPublic:
    rows = session.execute(
        select(CartItem, Product)
        .join(Product, CartItem.product_id == Product.id)
        .where(CartItem.user_id == user.id, Product.is_active.is_(True))
        .order_by(CartItem.id)
    ).all()

    items = [
        CartItemPublic(
            product_id=product.id,
            name=product.name,
            image_url=product.image_url,
            unit_price=product.price,
            quantity=item.quantity,
            subtotal=product.price * item.quantity,
        )
        for item, product in rows
    ]
    total = sum((i.subtotal for i in items), Decimal("0.00"))
    return CartPublic(items=items, total=total)


def add_item(session: Session, user: User, product_id: int, quantity: int) -> CartPublic:
    product = _get_active_product(session, product_id)

    try:
        item = _get_user_item(session, user, product_id)
    except CartItemNotFoundError:
        item = None

    new_quantity = quantity + (item.quantity if item else 0)
    _check_quantity(product, new_quantity)

    if item:
        item.quantity = new_quantity
    else:
        session.add(CartItem(user_id=user.id, product_id=product_id, quantity=quantity))
    session.commit()
    return get_cart(session, user)


def update_item(
    session: Session, user: User, product_id: int, quantity: int
) -> CartPublic:
    item = _get_user_item(session, user, product_id)
    product = _get_active_product(session, product_id)
    _check_quantity(product, quantity)

    item.quantity = quantity
    session.commit()
    return get_cart(session, user)


def remove_item(session: Session, user: User, product_id: int) -> None:
    item = _get_user_item(session, user, product_id)
    session.delete(item)
    session.commit()


def clear_cart(session: Session, user: User) -> None:
    session.execute(delete(CartItem).where(CartItem.user_id == user.id))
    session.commit()

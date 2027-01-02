from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

MAX_ITEM_QUANTITY = 20


class CartItemAdd(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: int
    quantity: int = Field(default=1, ge=1, le=MAX_ITEM_QUANTITY)


class CartItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: int = Field(ge=1, le=MAX_ITEM_QUANTITY)


class CartItemPublic(BaseModel):
    product_id: int
    name: str
    image_url: str | None
    unit_price: Decimal
    quantity: int
    subtotal: Decimal


class CartPublic(BaseModel):
    items: list[CartItemPublic]
    total: Decimal

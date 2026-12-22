"""Schemas for SDK structuredContent. Preserve omitted fields in domain errors."""

from pydantic import BaseModel, ConfigDict


class Result(BaseModel):
    model_config = ConfigDict(extra="forbid")
    error: str | None = None

    def model_dump(self, **kw):
        return super().model_dump(exclude_unset=True, **kw)


class DishLine(BaseModel):
    dish_id: str
    name: str
    restaurant_id: str
    restaurant: str
    cuisine: str
    rating: float
    price: int
    spice: int
    diet: str
    allergens: list[str] | None
    eta: int
    available: bool
    quantity: int | None = None
    frequency: int | None = None


class MenuResult(Result):
    meal: str | None = None
    dishes: list[DishLine] | None = None
    fee: int | None = None


class PlanResult(MenuResult):
    fees: int | None = None
    total: int | None = None
    budget: int | None = None
    restaurant: str | None = None
    eta: int | None = None
    explanation: str | None = None


class CartResult(Result):
    cart_id: str | None = None
    version: int | None = None
    items: list[DishLine] | None = None
    restaurant: str | None = None
    subtotal: int | None = None
    fees: int | None = None
    taxes: int | None = None
    total: int | None = None
    budget: int | None = None
    eta: int | None = None
    within_budget: bool | None = None
    safe: bool | None = None
    warnings: list[str] | None = None


class Preview(CartResult):
    address: str | None = None
    confirmation_id: str | None = None
    expires: float | None = None
    high_value_required: bool | None = None


class Event(BaseModel):
    status: str
    at: float


class Order(CartResult):
    address: str | None = None
    order_id: str | None = None
    status: str | None = None
    timeline: list[Event] | None = None


class Orders(Result):
    orders: list[Order] | None = None


class Approved(Result):
    approved: bool | None = None


outputs = dict(
    meal=MenuResult,
    search_restaurants=MenuResult,
    get_menu=MenuResult,
    usual=MenuResult,
    similar=MenuResult,
    optimize_cart=PlanResult,
    history=Orders,
    view_cart=CartResult,
    add_to_cart=CartResult,
    set_budget=CartResult,
    preview_order=Preview,
    place_order=Order,
    track_order=Order,
    cancel_order=Order,
    approve_high_value=Approved,
)

from concurrent.futures import ThreadPoolExecutor
from backend.app.auth import *
from backend.app.commerce import run, stages
import pytest


def new():
    return validate(
        create(Profile(city="Bangalore", diet="veg", allergens=[], budget=5000))[
            "token"
        ]
    )


def preview(u, n=1):
    run(u, "add_to_cart", dish_id="d1", quantity=n)
    return run(u, "preview_order")["confirmation_id"]


def place(u, k):
    return run(u, "place_order", confirmation_id=k)


def test_race():
    u = new()
    key = preview(u)
    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(lambda _: place(u, key), range(2)))
    assert sum("order_id" in x for x in answers) == 1
    assert len(run(u, "history")["orders"]) == 1


@pytest.mark.parametrize(
    "cause", ["address", "price", "expiry", "quantity", "budget", "diet"]
)
def test_change(cause):
    u = new()
    key = preview(u)
    try:
        if cause == "price":
            with tx() as db:
                db.execute(
                    dishes.update().where(dishes.c.id == "d1").values(price=12100)
                )
        if cause in ("address", "diet"):
            p = me(u)
            p[cause] = "new" if cause == "address" else "jain"
            update_profile(Profile(**p), u)
        if cause == "budget":
            run(u, "set_budget", budget=300)
        if cause == "quantity":
            run(u, "add_to_cart", dish_id="d1")
        if cause == "expiry":
            with tx() as db:
                db.execute(checks.update().where(checks.c.id == key).values(expires=0))
        assert place(u, key)["error"] == (
            "CONFIRMATION_EXPIRED" if cause == "expiry" else "CART_CHANGED"
        )
        assert not run(u, "history")["orders"]
    finally:
        if cause == "price":
            with tx() as db:
                db.execute(
                    dishes.update().where(dishes.c.id == "d1").values(price=12000)
                )


def test_isolation_high():
    u, v = new(), new()
    key = preview(u, 20)
    assert place(v, key)["error"] == "CONFIRMATION_REQUIRED"
    assert place(u, key)["error"] == "HIGH_VALUE_CONFIRMATION_REQUIRED"
    assert run(u, "approve_high_value", confirmation_id=key)["approved"]

    def retry():
        return run(u, "place_order", confirmation_id=key, idempotency_key="retry")[
            "order_id"
        ]

    oid = retry()
    assert retry() == oid
    assert place(u, key)["error"] == "CONFIRMATION_ALREADY_USED"
    assert run(v, "track_order", order_id=oid)["error"] == "NOT_FOUND"
    assert run(v, "cancel_order", order_id=oid)["error"] == "NOT_FOUND"
    assert not run(v, "view_cart")["items"]
    with tx() as db:
        start = time.time() - 10000
        db.execute(orders.update().where(orders.c.id == oid).values(start=start))
        db.execute(events.update().where(events.c.order_id == oid).values(at=start))
    assert [
        x["status"] for x in run(u, "track_order", order_id=oid)["timeline"]
    ] == stages
    assert run(u, "cancel_order", order_id=oid)["error"] == "ORDER_NOT_CANCELLABLE"
    assert run(u, "usual")["dishes"][0]["dish_id"] == "d1"

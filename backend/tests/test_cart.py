from backend.app.auth import *
from backend.app.commerce import run


def user(diet="veg", budget=500):
    return validate(
        create(
            Profile(diet=diet, allergens=["Peanuts"], budget=budget, city="Bangalore")
        )["token"]
    )


def test_cart():
    u = user()
    assert run(u, "preview_order")["error"] == "CART_EMPTY"
    for k, err in [
        ("d3", "ALLERGEN_CONFLICT"),
        ("d6", "ALLERGEN_CONFLICT"),
        ("d4", "DIET_VIOLATION"),
        ("d9", "RESTAURANT_CLOSED"),
    ]:
        assert run(u, "add_to_cart", dish_id=k)["error"] == err
    assert run(u, "add_to_cart", dish_id="d1")["total"] == 140
    assert (
        run(u, "add_to_cart", action="swap", replace_id="d1", dish_id="d3")["error"]
        == "ALLERGEN_CONFLICT"
    )
    assert run(u, "view_cart")["total"] == 140
    assert run(u, "add_to_cart", dish_id="d1", quantity=4)["error"] == "BUDGET_EXCEEDED"
    assert run(user("jain"), "add_to_cart", dish_id="d1")["error"] == "DIET_VIOLATION"
    assert run(user("eggetarian"), "add_to_cart", dish_id="d4")["safe"]
    assert run(user("nonveg"), "add_to_cart", dish_id="d5")["safe"]

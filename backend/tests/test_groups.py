from backend.app.groups import *
from backend.app.auth import Profile, create, validate, update_profile
from backend.app.commerce import run


def person(diet):
    return validate(
        create(Profile(city="Bangalore", diet=diet, allergens=[], budget=500))["token"]
    )


def test_group():
    host, guest, outsider = person("nonveg"), person("jain"), person("veg")
    token = invite(host)["invitation"]
    body = Contribution(invitation=token, dish_id="d2", quantity=1)
    assert contribute(body, guest) == {"contributed": {"d2": 1}, "subtotal": 105}
    assert contribute(body, outsider) == {"error": "FORBIDDEN"}
    assert run(host, "add_to_cart", dish_id="d5")["error"] == "GROUP_SAFETY_CONFLICT"
    assert run(host, "add_to_cart", action="clear")["error"] == "GROUP_ITEM_RESERVED"
    assert run(guest, "preview_order")["error"] == "CART_EMPTY"
    key = run(host, "preview_order")["confirmation_id"]
    assert (
        run(guest, "place_order", confirmation_id=key)["error"]
        == "CONFIRMATION_REQUIRED"
    )
    assert run(host, "place_order", confirmation_id=key)["status"] == "PLACED"
    assert contribute(body, guest)["error"] == "FORBIDDEN"


def test_expire_close():
    h, g = person("veg"), person("veg")
    token = invite(h)["invitation"]
    body = Contribution(invitation=token, dish_id="d1", quantity=1)
    assert contribute(body, g)["subtotal"] == 120
    with tx() as db:
        db.execute(
            invites.update().where(invites.c.id == fingerprint(token)).values(expires=0)
        )
    assert contribute(body, g)["error"] == "FORBIDDEN"
    update_profile(Profile(city="Bangalore", diet="jain", allergens=[], budget=500), g)
    assert run(h, "preview_order")["error"] == "GROUP_SAFETY_CONFLICT"
    close_group(h)
    assert not run(h, "view_cart")["items"]

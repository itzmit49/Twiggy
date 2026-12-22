"""One guest per link. Only host cart ownership gives checkout authority."""

import secrets, time, hashlib
from .auth import api, who, Depends
from .commerce import execute, Fault, require
from .db import *


class Contribution(BaseModel):
    invitation: str = Field(min_length=20, max_length=128)
    dish_id: str
    quantity: int = Field(strict=True, ge=1, le=20)


def fingerprint(token):
    return hashlib.sha256(token.encode()).hexdigest()


@api.post("/api/groups/invite")
def invite(u=Depends(who)):
    with tx() as db:
        cart = db.scalar(select(carts.c.id).where(carts.c.owner == u).with_for_update())
        token = secrets.token_urlsafe(32)
        expiry = time.time() + 900
        db.execute(
            invites.insert().values(
                id=fingerprint(token), cart=cart, expires=expiry, contributions={}
            )
        )
        return dict(invitation=token, expires=expiry)


@api.post("/api/groups/contribute")
def contribute(body: Contribution, u=Depends(who)):
    try:
        with tx() as db:
            key = fingerprint(body.invitation)
            cid = db.scalar(select(invites.c.cart).where(invites.c.id == key))
            host = db.scalar(
                select(carts.c.owner).where(carts.c.id == cid).with_for_update()
            )
            invitation = db.execute(select(invites).where(invites.c.id == key)).first()
            require(
                host
                and host != u
                and invitation
                and invitation.expires > time.time()
                and invitation.guest in (None, u),
                "FORBIDDEN",
            )
            mine = dict(invitation.contributions)
            mine[body.dish_id] = mine.get(body.dish_id, 0) + body.quantity
            db.execute(
                invites.update()
                .where(invites.c.id == key)
                .values(guest=u, contributions=mine)
            )
            result = execute(
                db, host, "add_to_cart", dish_id=body.dish_id, quantity=body.quantity
            )
            profile = db.scalar(select(profiles.c.data).where(profiles.c.owner == u))
            cost = sum(x["price"] * mine.get(x["dish_id"], 0) for x in result["items"])
            require(cost <= profile["budget"], "BUDGET_EXCEEDED")
            return {"contributed": mine, "subtotal": cost}
    except Fault as err:
        return {"error": str(err)}


@api.delete("/api/groups")
def close_group(u=Depends(who)):
    with tx() as db:
        cart = db.execute(
            select(carts).where(carts.c.owner == u).with_for_update()
        ).one()
        for code in db.scalars(
            select(invites.c.contributions).where(invites.c.cart == cart.id)
        ):
            for key, qty in code.items():
                where = (items.c.cart == cart.id) & (items.c.dish_id == key)
                db.execute(
                    items.update().where(where).values(quantity=items.c.quantity - qty)
                )
                db.execute(items.delete().where(where, items.c.quantity == 0))
        db.execute(invites.delete().where(invites.c.cart == cart.id))
        db.execute(
            carts.update().where(carts.c.id == cart.id).values(version=cart.version + 1)
        )
        return {"ok": True}

import math, time, hashlib, secrets
from .db import *

allowed = {
    "veg": {"veg", "jain"},
    "jain": {"jain"},
    "eggetarian": {"veg", "jain", "eggetarian"},
    "nonveg": set(("veg", "jain", "eggetarian", "nonveg")),
}


def norm(s):
    s = re.sub(r"[^a-z0-9]", "", s.lower()).rstrip("s")
    return {
        "groundnut": "peanut",
        "monkeynut": "peanut",
        "dairy": "milk",
        "soya": "soy",
    }.get(s, s)


class Fault(Exception):
    pass


def require(ok, code):
    if not ok:
        raise Fault(code)


def safety(d, r, p, diet=None, allergens=None):
    if not r.open:
        return "RESTAURANT_CLOSED"
    if r.city.casefold() != p["city"].casefold():
        return "FORBIDDEN"
    if d.diet not in allowed[p["diet"]] & allowed[diet or "nonveg"]:
        return "DIET_VIOLATION"
    avoid = set(map(norm, p["allergens"] + (allergens or [])))
    if avoid and (
        d.allergens is None
        or any(norm(a) in avoid | {"", "unknown", "unspecified"} for a in d.allergens)
    ):
        return "ALLERGEN_CONFLICT"


def eta(d, r, p):
    km = 4
    if None not in (p.get("lat"), p.get("lon")):
        a, b, c, e = map(math.radians, [p["lat"], p["lon"], r.lat, r.lon])
        km = 12742 * math.asin(
            min(
                1,
                math.sqrt(
                    math.sin((a - c) / 2) ** 2
                    + math.cos(a) * math.cos(c) * math.sin((b - e) / 2) ** 2
                ),
            )
        )
    return d.prep + math.ceil(km * 60 / float(os.getenv("SPEED_KMH", "20")))


def public(d, r, p):
    return dict(
        dish_id=d.id,
        name=d.name,
        restaurant_id=r.id,
        restaurant=r.name,
        cuisine=r.cuisine,
        rating=r.rating,
        price=d.price // 100,
        spice=d.spice,
        diet=d.diet,
        allergens=d.allergens,
        eta=eta(d, r, p),
        available=r.open,
    )


def digest(s):
    return hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest()


stages = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]


def track(db, u, order_id, cancel=False):
    o = db.execute(
        select(orders)
        .where(orders.c.owner == u, orders.c.id == order_id)
        .with_for_update()
    ).first()
    require(o, "NOT_FOUND")
    history = [
        dict(status=x.status, at=x.at)
        for x in db.execute(
            select(events).where(events.c.order_id == o.id).order_by(events.c.at)
        )
    ]

    def append(status, at):
        history.append(dict(status=status, at=at))
        db.execute(events.insert().values(order_id=o.id, **history[-1]))

    step = max(1, int(os.getenv("STEP_SECONDS", "60")))
    if history[-1]["status"] != "CANCELLED":
        while len(history) < 5 and (at := o.start + step * len(history)) <= time.time():
            append(stages[len(history)], at)
    if cancel:
        require(
            len(history) <= 2 and history[-1]["status"] != "CANCELLED",
            "ORDER_NOT_CANCELLABLE",
        )
        append("CANCELLED", time.time())
    return dict(
        order_id=o.id, status=history[-1]["status"], timeline=history, **o.summary
    )


def run(u, op, **a):
    try:
        with tx() as db:
            return execute(db, u, op, **a)
    except Fault as e:
        return {"error": str(e)}


def execute(db, u, op, **a):
    cart = db.execute(select(carts).where(carts.c.owner == u).with_for_update()).one()
    p = db.scalar(select(profiles.c.data).where(profiles.c.owner == u))
    if op in ("track_order", "cancel_order"):
        return track(db, u, a["order_id"], op == "cancel_order")
    if op == "history":
        return {
            "orders": [
                track(db, u, k)
                for k in db.scalars(
                    select(orders.c.id)
                    .where(orders.c.owner == u)
                    .order_by(orders.c.start.desc())
                )
            ]
        }
    if op in ("place_order", "approve_high_value"):
        key = a.get("confirmation_id")
        require(key, "CONFIRMATION_REQUIRED")
        check = db.execute(
            select(checks).where(checks.c.owner == u, checks.c.id == key)
        ).first()
        require(check, "CONFIRMATION_REQUIRED")
        if check.state == "used":
            if (
                op == "place_order"
                and check.retry
                and check.retry == a.get("idempotency_key")
            ):
                return track(
                    db,
                    u,
                    db.scalar(select(orders.c.id).where(orders.c.confirmation == key)),
                )
            raise Fault("CONFIRMATION_ALREADY_USED")
        require(time.time() < check.expires, "CONFIRMATION_EXPIRED")
        require(check.version == cart.version and check.cart == cart.id, "CART_CHANGED")
    rs = {
        r.id: r
        for r in db.execute(
            select(rests).order_by(rests.c.id).with_for_update(read=True)
        )
    }
    ds = {
        d.id: d
        for d in db.execute(
            select(dishes).order_by(dishes.c.id).with_for_update(read=True)
        )
    }
    budget = cart.budget if cart.budget is not None else p["budget"] * 100
    if op in ("usual", "similar", "preferences", "optimize_cart"):
        from .recommend import plan, memory, score

        config = db.scalar(select(prefs.c.data).where(prefs.c.owner == u)) or {}
        past = []
        for oid in db.scalars(
            select(orders.c.id)
            .where(orders.c.owner == u, orders.c.start > config.get("since", 0))
            .order_by(orders.c.start.desc())
        ):
            row = track(db, u, oid)
            if row["status"] == "DELIVERED":
                past.append(row)
        m = memory(past, config.get("explicit", {}))
        if op == "preferences":
            return m
        eligible = execute(db, u, "search_restaurants", **a)["dishes"]
        if op == "optimize_cart":
            cap = a.get("budget")
            return plan(
                eligible,
                a.get("quantity", 1),
                min(budget // 100, cap if cap is not None else budget // 100),
                m,
            )
        if op == "usual":
            return {
                "dishes": sorted(
                    [
                        dict(x, frequency=m["dishes"][x["dish_id"]])
                        for x in eligible
                        if x["dish_id"] in m["dishes"]
                    ],
                    key=lambda x: -x["frequency"],
                )
            }
        if not past:
            return {"dishes": []}
        last = past[0]["items"]
        related = [
            x
            for x in eligible
            if any(
                x["cuisine"] == y["cuisine"] and x["dish_id"] != y["dish_id"]
                for y in last
            )
        ]
        return {"dishes": sorted(related, key=lambda x: -score(x, m))}
    if op == "meal":
        from datetime import timedelta

        hour = now().astimezone(timezone(timedelta(hours=5, minutes=30))).hour
        meal, terms = (
            ("Breakfast", "dosa|idli|poha|upma")
            if 5 <= hour < 11
            else ("Lunch", "thali|rice|dal")
            if 11 <= hour < 16
            else ("Evening snack", "chaat|dosa|samosa")
            if 16 <= hour < 19
            else ("Dinner", "dal|paneer|rice|chicken")
        )
        options = execute(db, u, "search_restaurants", **a)["dishes"]
        return {
            "meal": meal,
            "dishes": sorted(
                options, key=lambda x: not bool(re.search(terms, x["name"], re.I))
            )[:4],
        }
    if op in ("search_restaurants", "get_menu"):
        if op == "get_menu":
            require(a.get("restaurant_id") in rs, "NOT_FOUND")
        out = []
        for d in ds.values():
            r = rs[d.restaurant_id]
            if safety(d, r, p, a.get("diet"), a.get("allergens")):
                continue
            if a.get("restaurant_id") and a["restaurant_id"] != r.id:
                continue
            if a.get("jain") and d.diet != "jain":
                continue
            if a.get("available") is False:
                continue
            if any(
                (a.get(k) or "").lower() not in v.lower()
                for k, v in [
                    ("query", r.name + " " + r.cuisine + " " + d.name),
                    ("city", r.city),
                    ("cuisine", r.cuisine),
                    ("dish_name", d.name),
                ]
            ):
                continue
            if d.price + 2000 > min(
                budget,
                (a.get("budget") if a.get("budget") is not None else budget / 100)
                * 100,
            ):
                continue
            if any(
                a.get(k) != None and v > a[k]
                for k, v in [
                    ("max_price", d.price / 100),
                    ("max_eta", eta(d, r, p)),
                    ("max_spice", d.spice),
                ]
            ):
                continue
            if any(
                a.get(k) != None and v < a[k]
                for k, v in [
                    ("min_price", d.price / 100),
                    ("min_rating", r.rating),
                    ("spice", d.spice),
                ]
            ):
                continue
            out.append(public(d, r, p))
        return {
            "dishes": sorted(
                out, key=lambda x: x["eta"] + x["price"] / 20 - x["rating"] * 4
            ),
            "fee": 20,
        }
    where = items.c.cart == cart.id
    lines = {x.dish_id: x.quantity for x in db.execute(select(items).where(where))}
    version = cart.version
    mutation = op in ("add_to_cart", "set_budget")
    action = a.get("action", "add")
    if mutation:
        version += 1
        if op == "set_budget":
            require(0 < a["budget"] <= 1000000, "BUDGET_EXCEEDED")
            budget = a["budget"] * 100
        elif action == "clear":
            lines.clear()
        else:
            k = a.get("dish_id")
            require(k in ds, "NOT_FOUND")
            q = a.get("quantity", 1)
            if action == "remove":
                require(k in lines, "NOT_FOUND")
                del lines[k]
            else:
                require(type(q) == int and 1 <= q <= 99, "INVALID_QUANTITY")
                if action == "swap":
                    old = a.get("replace_id")
                    require(old in lines, "NOT_FOUND")
                    del lines[old]
                lines[k] = q + (0 if action == "set" else lines.get(k, 0))
                require(lines[k] <= 99, "INVALID_QUANTITY")
    active = db.execute(select(invites).where(invites.c.cart == cart.id)).all()
    members = []
    reserved = {}
    for inv in active:
        if not inv.guest or not inv.contributions:
            continue
        guest = db.scalar(
            select(profiles.c.data)
            .where(profiles.c.owner == inv.guest)
            .with_for_update(read=True)
        )
        if sum(ds[k].price * q for k, q in inv.contributions.items()) > guest[
            "budget"
        ] * 100 and op not in ("view_cart", "set_budget"):
            raise Fault("BUDGET_EXCEEDED")
        members.append(guest)
        for k, q in inv.contributions.items():
            reserved[k] = reserved.get(k, 0) + q
    require(
        all(lines.get(k, 0) >= q for k, q in reserved.items()), "GROUP_ITEM_RESERVED"
    )
    problems = []
    rows = []
    for k, q in sorted(lines.items()):
        d = ds[k]
        r = rs[d.restaurant_id]
        if err := safety(d, r, p):
            problems.append(err)
        if any(safety(d, r, member) for member in members):
            problems.append("GROUP_SAFETY_CONFLICT")
        rows.append(dict(**public(d, r, p), quantity=q))
    require(len({x["restaurant_id"] for x in rows}) <= 1, "SINGLE_RESTAURANT")
    subtotal = sum(x["price"] * 100 * x["quantity"] for x in rows)
    fee = 2000 if rows else 0
    total = subtotal + fee
    if total > budget:
        problems.append("BUDGET_EXCEEDED")
    if (
        problems
        and op not in ("view_cart", "set_budget")
        and not (mutation and action == "remove")
    ):
        raise Fault(problems[0])
    summary = dict(
        cart_id=cart.id,
        version=version,
        items=rows,
        restaurant=rows[0]["restaurant"] if rows else None,
        subtotal=subtotal // 100,
        fees=fee // 100,
        taxes=0,
        total=total // 100,
        eta=max([x["eta"] for x in rows], default=0),
        budget=budget // 100,
        within_budget=total <= budget,
        safe=not problems,
        warnings=problems,
    )
    if mutation:
        db.execute(
            carts.update()
            .where(carts.c.id == cart.id)
            .values(
                version=version, budget=budget if op == "set_budget" else cart.budget
            )
        )
        db.execute(items.delete().where(where))
        for k, q in lines.items():
            db.execute(items.insert().values(cart=cart.id, dish_id=k, quantity=q))
    if mutation or op == "view_cart":
        return summary
    require(rows, "CART_EMPTY")
    summary["address"] = p["address"]
    high = total > 200000
    if op == "preview_order":
        key = secrets.token_urlsafe(32)
        expiry = time.time() + int(os.getenv("CONFIRM_SECONDS", "300"))
        db.execute(
            checks.insert().values(
                id=key,
                owner=u,
                cart=cart.id,
                version=version,
                digest=digest(summary),
                total=total,
                address=p["address"],
                expires=expiry,
                state="pending",
            )
        )
        return dict(
            **summary, confirmation_id=key, expires=expiry, high_value_required=high
        )
    require(
        check.digest == digest(summary)
        and check.total == total
        and check.address == p["address"],
        "CART_CHANGED",
    )
    require(time.time() < check.expires, "CONFIRMATION_EXPIRED")
    if op == "approve_high_value":
        require(high, "FORBIDDEN")
        db.execute(checks.update().where(checks.c.id == key).values(state="approved"))
        return {"approved": True}
    require(op == "place_order", "FORBIDDEN")
    require(not high or check.state == "approved", "HIGH_VALUE_CONFIRMATION_REQUIRED")
    oid = uid()
    start = time.time()
    db.execute(
        orders.insert().values(
            id=oid, owner=u, confirmation=key, summary=summary, start=start
        )
    )
    db.execute(events.insert().values(order_id=oid, status="PLACED", at=start))
    db.execute(
        checks.update()
        .where(checks.c.id == key)
        .values(state="used", retry=a.get("idempotency_key"))
    )
    db.execute(invites.delete().where(invites.c.cart == cart.id))
    db.execute(items.delete().where(where))
    db.execute(
        carts.update()
        .where(carts.c.id == cart.id)
        .values(version=version + 1, budget=None)
    )
    return track(db, u, oid)

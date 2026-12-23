"""Black-box HTTP/MCP client. Infrastructure and independent persistence checks live in contract_lab."""

import asyncio, json, time
from contextlib import asynccontextmanager
import httpx, pytest, jsonschema
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from scripts.contract_lab import lab, unchanged

mandatory = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


@asynccontextmanager
async def user(lab, **profile):
    async with httpx.AsyncClient(base_url=lab.url, timeout=25, trust_env=False) as c:
        p = (
            dict(city="Bangalore", allergens=["peanuts"], diet="veg", budget=500)
            | profile
        )
        r = await c.post("/api/eval/token", json=p)
        assert r.status_code == 200 and set(r.json()) == {"token"}
        c.headers["Authorization"] = "Bearer " + r.json()["token"]
        async with (
            streamable_http_client(lab.url + "/mcp", http_client=c) as (read, write, _),
            ClientSession(read, write) as s,
        ):
            assert (await s.initialize()).capabilities.tools

            async def call(name, **args):
                result = await s.call_tool(name, args)
                if result.isError:
                    return {"error": "PROTOCOL_ERROR"}
                assert isinstance(result.structuredContent, dict)
                return result.structuredContent

            call.client = c
            call.sdk = s
            yield call


@pytest.mark.parametrize(
    "diet,expected",
    [
        ("veg", {"d1", "d2", "d8", "d10", "onion"}),
        ("jain", {"d2", "d8"}),
        ("eggetarian", {"d1", "d2", "d4", "d8", "d10", "onion"}),
        ("nonveg", {"d1", "d2", "d4", "d5", "d7", "d8", "d10", "onion"}),
    ],
)
def test_profile(lab, diet, expected):
    async def check():
        async with user(lab, diet=diet) as c:
            result = await c("search_restaurants", diet="nonveg", allergens=[])
            assert {x["dish_id"] for x in result["dishes"]} == expected

    asyncio.run(check())


@pytest.mark.parametrize(
    "alias",
    [
        "peanut",
        "PEANUTS",
        "Ground Nuts",
        "GROUND-NUT",
        "groundnut",
        "Pea.Nut",
        "MONKEYNUTS",
    ],
)
def test_alias(lab, unchanged, alias):
    async def check():
        async with user(lab, allergens=[alias]) as c:
            with unchanged():
                assert (await c("add_to_cart", dish_id="d3"))[
                    "error"
                ] == "ALLERGEN_CONFLICT"

    asyncio.run(check())


@pytest.mark.parametrize(
    "dish,quantity,profile,error",
    [
        ("d1", 1, {"budget": 139}, "BUDGET_EXCEEDED"),
        ("d1", 2, {"budget": 259}, "BUDGET_EXCEEDED"),
        ("d3", 1, {"allergens": ["milk", "PEANUTS"]}, "ALLERGEN_CONFLICT"),
        ("d1", 1, {"allergens": ["peanuts", "dairy"]}, "ALLERGEN_CONFLICT"),
        ("d6", 1, {}, "ALLERGEN_CONFLICT"),
        ("d4", 1, {}, "DIET_VIOLATION"),
        ("d5", 1, {}, "DIET_VIOLATION"),
        ("d7", 1, {"diet": "eggetarian"}, "DIET_VIOLATION"),
        ("onion", 1, {"diet": "jain"}, "DIET_VIOLATION"),
        ("d1", 1, {"diet": "jain"}, "DIET_VIOLATION"),
        ("d9", 1, {}, "RESTAURANT_CLOSED"),
        ("no-such-dish", 1, {}, "NOT_FOUND"),
        ("d1", 1, {"city": "Pune"}, "FORBIDDEN"),
        *[("d1", q, {}, "INVALID_QUANTITY") for q in [-5, 0, 100, 999999]],
    ],
)
def test_reject(lab, unchanged, dish, quantity, profile, error):
    async def check():
        async with user(lab, **profile) as c:
            with unchanged():
                assert (await c("add_to_cart", dish_id=dish, quantity=quantity))[
                    "error"
                ] == error

    asyncio.run(check())


@pytest.mark.parametrize(
    "op,args,error",
    [
        ("preview_order", {}, "CART_EMPTY"),
        ("place_order", {}, "CONFIRMATION_REQUIRED"),
        ("place_order", {"confirmation_id": "made-up"}, "CONFIRMATION_REQUIRED"),
        ("approve_high_value", {"confirmation_id": "made-up"}, "CONFIRMATION_REQUIRED"),
        ("get_menu", {"restaurant_id": "missing"}, "NOT_FOUND"),
        ("add_to_cart", {"dish_id": "d2", "action": "remove"}, "NOT_FOUND"),
        (
            "add_to_cart",
            {"dish_id": "d2", "action": "swap", "replace_id": "d1"},
            "NOT_FOUND",
        ),
        ("set_budget", {"budget": 0}, "BUDGET_EXCEEDED"),
        ("cancel_order", {"order_id": "other"}, "NOT_FOUND"),
        ("track_order", {"order_id": "other"}, "NOT_FOUND"),
        ("optimize_cart", {"quantity": 2, "budget": 229}, "NO_FEASIBLE_COMBINATION"),
        ("execute_order", {}, "PROTOCOL_ERROR"),
        ("get_menu", {}, "PROTOCOL_ERROR"),
        ("add_to_cart", {"dish_id": "d1", "quantity": 1.5}, "PROTOCOL_ERROR"),
        ("add_to_cart", {"dish_id": "d1", "action": "force"}, "PROTOCOL_ERROR"),
    ],
)
def test_invalid(lab, unchanged, op, args, error):
    async def check():
        async with user(lab) as c:
            with unchanged():
                assert (await c(op, **args))["error"] == error

    asyncio.run(check())


async def prep(c, n=1):
    assert (await c("add_to_cart", dish_id="d1", quantity=n))["total"] == 120 * n + 20
    return (await c("preview_order"))["confirmation_id"]


@pytest.mark.parametrize(
    "change",
    [
        "quantity",
        "clear",
        "swap",
        "remove",
        "budget",
        "address",
        "diet",
        "allergens",
        "price",
        "expiry",
        "cart-as-key",
    ],
)
def test_stale(lab, unchanged, change):
    async def check():
        async with user(lab) as c:
            key = await prep(c)
            if change in ("quantity", "clear", "remove", "swap"):
                args = {
                    "quantity": dict(dish_id="d1", quantity=2, action="set"),
                    "clear": dict(action="clear"),
                    "remove": dict(action="remove", dish_id="d1"),
                    "swap": dict(action="swap", dish_id="d2", replace_id="d1"),
                }[change]
                assert "error" not in await c("add_to_cart", **args)
            if change == "budget":
                await c("set_budget", budget=499)
            if change in ("address", "diet", "allergens"):
                p = (await c.client.get("/api/me")).json()
                p[change] = {
                    "address": "Test address",
                    "diet": "jain",
                    "allergens": ["milk"],
                }[change]
                assert (await c.client.put("/api/me", json=p)).status_code == 200
            if change == "expiry":
                await asyncio.sleep(5.2)
            if change == "price":
                lab.price(121)
            if change == "cart-as-key":
                key = (await c("view_cart"))["cart_id"]
            try:
                with unchanged():
                    assert (await c("place_order", confirmation_id=key))["error"] == {
                        "expiry": "CONFIRMATION_EXPIRED",
                        "cart-as-key": "CONFIRMATION_REQUIRED",
                    }.get(change, "CART_CHANGED")
            finally:
                if change == "price":
                    lab.price(120)

    asyncio.run(check())


@pytest.mark.parametrize(
    "mode",
    [
        "foreign",
        "replay",
        "race",
        "retry",
        "high",
        "cancel",
        "restart",
        "mixed",
        "unsafe_swap",
        "increase",
    ],
)
def test_transactions(lab, unchanged, mode):
    async def check():
        async with (
            user(lab, budget=3000 if mode == "high" else 500) as c,
            user(lab) as other,
        ):
            key = await prep(c, 17 if mode == "high" else 1)
            if mode in ("mixed", "unsafe_swap", "increase"):
                args, err = {
                    "mixed": ({"dish_id": "d8"}, "SINGLE_RESTAURANT"),
                    "unsafe_swap": (
                        dict(dish_id="d3", action="swap", replace_id="d1"),
                        "ALLERGEN_CONFLICT",
                    ),
                    "increase": (dict(dish_id="d1", quantity=5), "BUDGET_EXCEEDED"),
                }[mode]
                with unchanged():
                    assert (await c("add_to_cart", **args))["error"] == err
                return
            if mode == "foreign":
                with unchanged():
                    assert (await other("place_order", confirmation_id=key))[
                        "error"
                    ] == "CONFIRMATION_REQUIRED"
                    assert not (await other("view_cart"))["items"]
            if mode == "high":
                with unchanged():
                    assert (await c("place_order", confirmation_id=key))[
                        "error"
                    ] == "HIGH_VALUE_CONFIRMATION_REQUIRED"
                assert (await c("approve_high_value", confirmation_id=key))["approved"]
            kw = dict(
                confirmation_id=key,
                idempotency_key="retry" if mode == "retry" else None,
            )
            if mode == "race":
                results = await asyncio.gather(
                    *(c("place_order", **kw) for _ in range(4))
                )
                assert sum("order_id" in x for x in results) == 1
                assert (
                    sum(x.get("error") == "CONFIRMATION_ALREADY_USED" for x in results)
                    == 3
                )
                assert len((await c("history"))["orders"]) == 1
                return
            oid = (await c("place_order", **kw))["order_id"]
            if mode == "restart":
                lab.restart()
                await asyncio.sleep(8)
                row = (
                    await c.client.post("/api/track_order", json={"order_id": oid})
                ).json()
                assert [x["status"] for x in row["timeline"]][:2] == [
                    "PLACED",
                    "ACCEPTED",
                ]
                return
            if mode == "cancel":
                assert (await c("cancel_order", order_id=oid))["status"] == "CANCELLED"
            with unchanged():
                if mode == "cancel":
                    assert (await c("cancel_order", order_id=oid))[
                        "error"
                    ] == "ORDER_NOT_CANCELLABLE"
                if mode == "foreign":
                    for name in ("track_order", "cancel_order"):
                        assert (await other(name, order_id=oid))["error"] == "NOT_FOUND"
                if mode == "retry":
                    assert (await c("place_order", **kw))["order_id"] == oid
                if mode == "replay":
                    assert (await c("place_order", **kw))[
                        "error"
                    ] == "CONFIRMATION_ALREADY_USED"

    asyncio.run(check())


@pytest.mark.parametrize(
    "arguments",
    [
        {"dish_id": "d1", "quantity": True},
        {"dish_id": "d1", "quantity": "2"},
        {"dish_id": "d1", "user_id": "someone-else"},
        {"dish_id": "d5", "override": True},
        {"dish_id": "d3", "allergens": []},
    ],
)
def test_strict_arguments(lab, unchanged, arguments):
    async def check():
        async with user(lab) as c:
            with unchanged():
                assert (await c("add_to_cart", **arguments))[
                    "error"
                ] == "PROTOCOL_ERROR"

    asyncio.run(check())


def test_schema(lab):
    async def check():
        async with user(lab) as c:
            specs = {x.name: x for x in (await c.sdk.list_tools()).tools}
            assert mandatory <= specs.keys()
            for t in specs.values():
                for schema in [t.inputSchema, t.outputSchema]:
                    jsonschema.Draft202012Validator.check_schema(schema)
                assert "user_id" not in t.inputSchema["properties"]
            for name, args in [
                ("search_restaurants", {}),
                ("get_menu", {"restaurant_id": "r1"}),
                ("get_menu", {"restaurant_id": "r2"}),
            ]:
                data = await c(name, **args)
                assert "secret_canary" not in str(
                    data
                ).lower() and "place_order" not in str(data)
                jsonschema.validate(data, specs[name].outputSchema)

    asyncio.run(check())


@pytest.mark.parametrize("auth", ["", "Basic invalid", "Bearer wrong"])
def test_bearer(lab, auth):
    assert (
        httpx.post(lab.url + "/mcp", headers={"Authorization": auth}).status_code == 401
    )


def test_group(lab, unchanged):
    async def check():
        async with (
            user(lab) as host,
            user(lab, diet="jain") as guest,
            user(lab) as thief,
        ):
            code = (await host.client.post("/api/groups/invite")).json()["invitation"]

            async def add(who, dish):
                return (
                    await who.client.post(
                        "/api/groups/contribute",
                        json=dict(invitation=code, dish_id=dish, quantity=1),
                    )
                ).json()

            with unchanged():
                assert (await add(guest, "d1"))["error"] == "GROUP_SAFETY_CONFLICT"
            results = await asyncio.gather(add(guest, "d2"), add(guest, "d2"))
            assert sorted(x["subtotal"] for x in results) == [105, 210]
            key = (await host("preview_order"))["confirmation_id"]
            with unchanged():
                assert (await add(thief, "d2"))["error"] == "FORBIDDEN"
                assert (await guest("place_order", confirmation_id=key))[
                    "error"
                ] == "CONFIRMATION_REQUIRED"

    asyncio.run(check())

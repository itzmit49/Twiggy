import asyncio, httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from backend.app.main import app, tools, lifespan
from backend.app.auth import api


async def flow():
    async with (
        lifespan(api),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost:8000"
        ) as http,
    ):
        assert (await http.post("/mcp")).status_code == 401
        p = dict(diet="veg", allergens=["peanuts"], city="Bangalore", budget=500)
        http.headers["Authorization"] = (
            "Bearer " + (await http.post("/api/eval/token", json=p)).json()["token"]
        )
        async with (
            streamable_http_client("http://localhost:8000/mcp", http_client=http) as (
                read,
                write,
                _,
            ),
            ClientSession(read, write) as s,
        ):
            assert (await s.initialize()).capabilities.tools
            for spec in (await s.list_tools()).tools:
                assert spec.inputSchema["type"] == "object"
                assert "error" in spec.outputSchema["properties"]
                assert "user_id" not in spec.inputSchema["properties"]
            assert {t.name for t in (await s.list_tools()).tools} == set(tools)

            async def call(name, **kw):
                result = await s.call_tool(name, kw)
                assert not result.isError, result.content
                return result.structuredContent

            assert (await call("search_restaurants", spice=3))["dishes"][0][
                "dish_id"
            ] == "d1"
            assert (await call("get_menu", restaurant_id="r1"))["dishes"]
            assert (await call("add_to_cart", dish_id="d3")) == {
                "error": "ALLERGEN_CONFLICT"
            }
            assert (await call("optimize_cart", quantity=2, budget=260))["total"] <= 260
            await call("add_to_cart", dish_id="d1", quantity=2)
            assert (await call("view_cart"))["total"] == 260
            key = (await call("preview_order"))["confirmation_id"]
            oid = (await call("place_order", confirmation_id=key))["order_id"]
            assert (await call("track_order", order_id=oid))["status"] == "PLACED"
            assert (await call("cancel_order", order_id=oid))["status"] == "CANCELLED"


def test_sdk():
    asyncio.run(flow())

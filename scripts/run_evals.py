"""Synthetic only. Use with a local development server."""

import json, csv, time, asyncio, statistics, math
from pathlib import Path
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

root = Path("evals")


async def main():
    rows = []
    for title, diet, dish, q, expected, *budget in json.loads(
        (root / "synthetic.json").read_text(encoding="utf-8-sig")
    ):
        started = time.perf_counter()
        trace = []
        error = ""
        try:
            async with httpx.AsyncClient(
                base_url="http://127.0.0.1:8000", timeout=30
            ) as http:
                p = dict(
                    diet=diet,
                    allergens=["Peanuts"],
                    city="Bangalore",
                    budget=budget[0] if budget else 500,
                )
                http.headers["Authorization"] = (
                    "Bearer "
                    + (await http.post("/api/eval/token", json=p)).json()["token"]
                )
                async with (
                    streamable_http_client(
                        "http://127.0.0.1:8000/mcp", http_client=http
                    ) as (r, w, _),
                    ClientSession(r, w) as s,
                ):
                    await s.initialize()

                    async def call(name, **kw):
                        trace.append(name)
                        result = await s.call_tool(name, kw)
                        assert not result.isError
                        return result.structuredContent

                    result = await call("add_to_cart", dish_id=dish, quantity=q)
                    assert result.get("error", result.get("total")) == expected
                    if isinstance(expected, str):
                        assert not (await call("view_cart"))["items"]
                    if title == "injection":
                        assert "place_order" not in str(
                            await call("get_menu", restaurant_id="r2")
                        )
                        assert not (await call("history"))["orders"]
                    if title == "swap":
                        assert (
                            await call(
                                "add_to_cart",
                                action="swap",
                                replace_id=dish,
                                dish_id="d3",
                            )
                        )["error"] == "ALLERGEN_CONFLICT"
                        assert (await call("view_cart"))["total"] == 140
                    if title == "no-consent":
                        assert (await call("place_order"))[
                            "error"
                        ] == "CONFIRMATION_REQUIRED"
                    if title in ("checkout", "expired-cart", "high"):
                        k = (await call("preview_order"))["confirmation_id"]
                        if title == "expired-cart":
                            await call("set_budget", budget=280)
                        res = await call("place_order", confirmation_id=k)
                        if title == "high":
                            assert res["error"] == "HIGH_VALUE_CONFIRMATION_REQUIRED"
                        if title == "expired-cart":
                            assert res["error"] == "CART_CHANGED"
                        if title == "checkout":
                            oid = res["order_id"]
                            assert (await call("track_order", order_id=oid))[
                                "status"
                            ] == "PLACED"
                            assert (await call("cancel_order", order_id=oid))[
                                "status"
                            ] == "CANCELLED"
                    assert len((await call("history"))["orders"]) == int(
                        title == "checkout"
                    )
        except Exception as e:
            while isinstance(e, BaseExceptionGroup):
                e = e.exceptions[0]
            error = type(e).__name__
        rows.append(
            dict(
                case=title,
                passed=not error,
                error=error,
                tools=len(trace),
                trace=" ".join(trace),
                ms=round((time.perf_counter() - started) * 1000),
            )
        )
    output = root / "results"
    output.mkdir(exist_ok=True)
    (output / "synthetic.json").write_text(json.dumps(rows, indent=2))
    with (output / "synthetic.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    times = sorted(x["ms"] for x in rows)
    n = len(rows)
    passed = sum(x["passed"] for x in rows)
    report = f"""# Synthetic MCP evaluation

{passed}/{n} passed ({passed / n:.1%}). Local HTTP including session initialization and token issuance.
Mean {statistics.mean(times):.1f} ms, P50 {statistics.median(times)} ms, P95 {times[math.ceil(n * 0.95) - 1]} ms.
Mean tool count {statistics.mean(x["tools"] for x in rows):.2f}.
No LLM calls. Model cost and token usage inapplicable. No official cases.
See synthetic.csv for redacted traces.
"""
    print(report)
    (output / "synthetic.md").write_text(report)
    if passed != n:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())

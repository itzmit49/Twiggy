"""Single-kitchen meal planning. All prices here are whole INR from eligible search."""

from collections import Counter, defaultdict
from statistics import median
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class Favorites(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cuisine: str = Field("", max_length=80)
    restaurant_id: str = Field("", max_length=100)
    spice: int | None = Field(None, ge=0, le=3)


def memory(completed, explicit):
    dishes = Counter()
    restaurants = Counter()
    cuisines = Counter()
    heat = Counter()
    for order in completed:
        for item in order["items"]:
            n = item["quantity"]
            dishes[item["dish_id"]] += n
            restaurants[item["restaurant_id"]] += n
            cuisines[item["cuisine"]] += n
            heat[item["spice"]] += n
    return dict(
        dishes=dict(dishes.most_common()),
        restaurants=dict(restaurants.most_common()),
        cuisines=dict(cuisines.most_common()),
        spice=heat.most_common(1)[0][0] if heat else None,
        typical_budget=median(o["total"] for o in completed) if completed else None,
        explicit=explicit,
    )


def score(x, m):
    e = m["explicit"]
    heat = e.get("spice") if e.get("spice") is not None else m.get("spice")
    return (
        30 * (x["restaurant_id"] == e.get("restaurant_id"))
        + 25 * (x["cuisine"].casefold() == e.get("cuisine", "").casefold())
        + 12 * (heat == x["spice"])
        + min(10, m["dishes"].get(x["dish_id"], 0))
        + min(5, m["cuisines"].get(x["cuisine"], 0))
        + round(2 * x["rating"])
        - x["eta"] / 10
    )


def plan(eligible, n, limit, m):
    """Exact quantity with repetition. Prune states dominated by cheaper, better plans."""
    groups = defaultdict(list)
    for x in eligible:
        groups[x["restaurant_id"]].append(x)
    best = None
    for group in groups.values():
        frontier = {0: (0, ())}
        for _ in range(n):
            candidates = {}
            for cost, (utility, ids) in frontier.items():
                for x in group:
                    new = cost + x["price"]
                    if new + 20 > limit:
                        continue
                    value = (utility + score(x, m), ids + (x["dish_id"],))
                    if new not in candidates or candidates[new] < value:
                        candidates[new] = value
            frontier = {}
            peak = float("-inf")
            for cost, value in sorted(candidates.items()):
                if value[0] > peak:
                    peak = value[0]
                    frontier[cost] = value
        for cost, (utility, ids) in frontier.items():
            candidate = (utility, -cost, ids)
            if best is None or candidate > best:
                best = candidate
    if not best:
        return dict(
            error="NO_FEASIBLE_COMBINATION",
            explanation="No single kitchen can supply this quantity within all limits. Change the quantity or budget explicitly.",
            dishes=[],
        )
    _, negative, ids = best
    counts = Counter(ids)
    rows = [
        dict(x, quantity=counts[x["dish_id"]])
        for x in eligible
        if x["dish_id"] in counts
    ]
    return dict(
        dishes=rows,
        restaurant=rows[0]["restaurant"],
        total=20 - negative,
        fees=20,
        eta=max(x["eta"] for x in rows),
        budget=limit,
    )

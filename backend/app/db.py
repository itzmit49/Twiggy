import os, uuid, csv, json, re
from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager
from sqlalchemy import *
from pydantic import BaseModel, Field, TypeAdapter
from typing import Literal

from dotenv import load_dotenv

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///twiggy.db"))


@event.listens_for(engine, "connect")
def configure(conn, _):
    if engine.dialect.name == "sqlite":
        conn.execute("pragma foreign_keys=on")
        conn.execute("pragma busy_timeout=15000")


def now():
    return datetime.now(timezone.utc)


def uid():
    return str(uuid.uuid4())


meta = MetaData()


def col(name, t=String, **kw):
    return Column(name, t, nullable=False, **kw)


def ref(name, target):
    return Column(name, String, ForeignKey(target + ".id"), nullable=False, index=True)


def table(name, *fields):
    return Table(
        name,
        meta,
        col("id", primary_key=True, default=uid),
        *fields,
        col("created", DateTime(timezone=True), default=now),
    )


users = table(
    "users",
    col("email", unique=True),
    col("password"),
    col("epoch", Integer, default=0),
)
profiles = table(
    "profiles", ref("owner", "users"), col("data", JSON), UniqueConstraint("owner")
)
rests = table(
    "restaurants",
    col("name"),
    col("city"),
    col("cuisine"),
    col("lat", Float),
    col("lon", Float),
    col("rating", Float),
    col("open", Boolean),
    col("description"),
)
dishes = table(
    "dishes",
    ref("restaurant_id", "restaurants"),
    col("name"),
    col("diet"),
    col("price", Integer),
    col("spice", Integer),
    col("prep", Integer),
    Column("allergens", JSON),
)
carts = table(
    "carts",
    ref("owner", "users"),
    col("version", Integer, default=0),
    Column("budget", Integer),
    UniqueConstraint("owner"),
)
items = table(
    "cart_items",
    ref("cart", "carts"),
    ref("dish_id", "dishes"),
    col("quantity", Integer),
    UniqueConstraint("cart", "dish_id"),
)
checks = table(
    "confirmations",
    ref("owner", "users"),
    ref("cart", "carts"),
    col("version", Integer),
    col("digest"),
    col("total", Integer),
    col("address"),
    col("expires", Float),
    col("state"),
    Column("retry", String),
)
orders = table(
    "orders",
    ref("owner", "users"),
    ref("confirmation", "confirmations"),
    col("summary", JSON),
    col("start", Float),
    UniqueConstraint("confirmation"),
)
events = table(
    "events",
    ref("order_id", "orders"),
    col("status"),
    col("at", Float),
    UniqueConstraint("order_id", "status"),
)
sessions = table("sessions", ref("owner", "users"), col("state", JSON))
messages = table("messages", ref("session", "sessions"), col("role"), col("body"))
prefs = table(
    "preferences", ref("owner", "users"), col("data", JSON), UniqueConstraint("owner")
)
audit = table("audit", col("kind"))


@contextmanager
def tx():
    with engine.begin() as db:
        if engine.dialect.name == "sqlite":
            db.exec_driver_sql("BEGIN IMMEDIATE")
        yield db


Diet = Literal["veg", "jain", "eggetarian", "nonveg"]


class Restaurant(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    lat: float
    lon: float
    rating: float = Field(ge=0, le=5)
    open: bool
    description: str = ""


class Dish(BaseModel):
    id: str
    restaurant_id: str
    name: str
    diet: Diet
    price: int = Field(gt=0, le=100000)
    spice: int = Field(ge=0, le=3)
    prep: int = Field(ge=0)
    allergens: list[str] | None = None


def seed(folder="data", mapping=None):
    with tx() as db:
        for table_, schema in [(rests, Restaurant), (dishes, Dish)]:
            path = Path(folder) / table_.name
            js = path.with_suffix(".json")
            with (js if js.exists() else path.with_suffix(".csv")).open(
                encoding="utf-8-sig"
            ) as f:
                rows = json.load(f) if js.exists() else list(csv.DictReader(f))
            seen = set()
            for raw in rows:
                row = {
                    (mapping or {}).get(table_.name, {}).get(k, k): v
                    for k, v in raw.items()
                }
                if isinstance(row.get("allergens"), str):
                    row["allergens"] = json.loads(row["allergens"] or "null")
                data = schema.model_validate(row).model_dump()
                key = data["id"]
                if key in seen:
                    raise ValueError("duplicate " + key)
                seen.add(key)
                if schema is Dish:
                    data["price"] *= 100
                elif re.search("ignore|place_order", data["description"], re.I):
                    db.execute(audit.insert().values(kind="suspicious catalogue text"))
                where = table_.c.id == key
                if db.scalar(select(table_.c.id).where(where)):
                    db.execute(table_.update().where(where).values(**data))
                else:
                    db.execute(table_.insert().values(**data))
            print(table_.name, len(seen))


if __name__ == "__main__":
    meta.create_all(engine)
    seed()

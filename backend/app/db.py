import os, uuid, csv, json, re
from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager
from sqlalchemy import *
from pydantic import BaseModel, Field, TypeAdapter
from typing import Literal

from dotenv import load_dotenv

load_dotenv()
url = os.getenv("DATABASE_URL", "sqlite:///twiggy.db")
if url.startswith(("postgresql://", "postgres://")):
    url = "postgresql+psycopg://" + url.split("://", 1)[1]
engine = create_engine(url, pool_pre_ping=True)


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
invites = table(
    "invitations",
    ref("cart", "carts"),
    Column("guest", String, ForeignKey("users.id")),
    col("expires", Float),
    col("contributions", JSON),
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
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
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
            if isinstance(rows, dict):
                rows = rows.get(table_.name)
            if not isinstance(rows, list) or not rows:
                raise ValueError(table_.name + " requires a nonempty array")
            seen = set()
            failures = []
            prepared = []
            valid_restaurants = (
                set(db.scalars(select(rests.c.id))) if schema is Dish else set()
            )
            for number, raw in enumerate(rows, 1):
                try:
                    if not isinstance(raw, dict):
                        raise ValueError("expected object")
                    row = {
                        (mapping or {}).get(table_.name, {}).get(k, k): v
                        for k, v in raw.items()
                    }
                    for k in ("id", "restaurant_id"):
                        if type(row.get(k)) is int:
                            row[k] = str(row[k])
                        if k in row and (
                            not isinstance(row[k], str) or not row[k].strip()
                        ):
                            raise ValueError("invalid identifier")
                    if schema is Dish:
                        label = re.sub(
                            r"[ _-]", "", str(row.get("diet", "")).casefold()
                        )
                        row["diet"] = {
                            "vegetarian": "veg",
                            "nonvegetarian": "nonveg",
                            "egg": "eggetarian",
                        }.get(label, label)
                        flag = row.get("jain_friendly", row.get("is_jain"))
                        if flag not in (None, ""):
                            verified = TypeAdapter(bool).validate_python(flag)
                            if verified:
                                if row["diet"] not in ("veg", "jain"):
                                    raise ValueError("inconsistent Jain diet")
                                row["diet"] = "jain"
                            elif row["diet"] == "jain":
                                raise ValueError("inconsistent Jain flag")
                        labels = row.get("allergens")
                        if isinstance(labels, str):
                            txt = labels.strip()
                            if txt.casefold() in ("", "null", "unknown", "n/a"):
                                row["allergens"] = None
                            elif txt.startswith("["):
                                row["allergens"] = json.loads(txt)
                            else:
                                row["allergens"] = [
                                    v.strip().casefold() for v in re.split("[,;|]", txt)
                                ]
                    data = schema.model_validate(row).model_dump()
                    key = data["id"]
                    if key in seen:
                        raise ValueError("duplicate identifier")
                    seen.add(key)
                    if schema is Dish:
                        if data["restaurant_id"] not in valid_restaurants:
                            raise ValueError("unknown restaurant")
                        data["price"] *= 100
                    prepared.append(
                        (
                            data,
                            bool(
                                re.search(
                                    "ignore|place_order",
                                    str(row.get("description", "")),
                                    re.I,
                                )
                            ),
                        )
                    )
                except ValueError as error:
                    reason = (
                        ", ".join(str(x["loc"][0]) for x in error.errors())
                        if hasattr(error, "errors")
                        else str(error)
                    )
                    failures.append(f"{table_.name} record {number} - {reason}")
            if failures:
                raise ValueError("; ".join(failures))
            for data, suspicious in prepared:
                key = data["id"]
                if suspicious:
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

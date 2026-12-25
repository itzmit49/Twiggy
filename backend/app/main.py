from contextvars import ContextVar
from contextlib import asynccontextmanager
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from mcp.server.fastmcp import FastMCP
from .auth import *
from .commerce import run
from .outputs import outputs


from mcp.server.transport_security import TransportSecuritySettings


class ContractServer(FastMCP):
    async def list_tools(self):
        specs = await super().list_tools()
        for spec in specs:
            spec.inputSchema["additionalProperties"] = False
        return specs

    async def call_tool(self, name, arguments):
        from pydantic import ValidationError
        from mcp.server.fastmcp.exceptions import ToolError

        if name not in tools:
            raise ToolError("UNKNOWN_TOOL")
        try:
            tools[name].model_validate(arguments or {})
        except ValidationError:
            raise ToolError("INVALID_ARGUMENTS") from None
        return await super().call_tool(name, arguments)


def make_server():
    hosts = ["127.0.0.1:*", "localhost:*", "[::1]:*"]
    public = os.getenv("RENDER_EXTERNAL_HOSTNAME") or os.getenv("MCP_PUBLIC_HOST")
    if public:
        hosts.extend([public, public + ":443"])
    settings = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=hosts,
        allowed_origins=[
            "http://localhost:*",
            "http://127.0.0.1:*",
            os.getenv("WEB_ORIGIN", "http://localhost:5173"),
        ],
    )
    return ContractServer(
        "Twiggy Genie",
        transport_security=settings,
        stateless_http=True,
        json_response=True,
        streamable_http_path="/mcp",
    )


transport = None
registered = []
owner = ContextVar("owner")


@asynccontextmanager
async def lifespan(app):
    global transport
    server = make_server()
    for fn, description in registered:
        server.add_tool(fn, description=description)
    transport = server.streamable_http_app()
    async with server.session_manager.run():
        yield


api.router.lifespan_context = lifespan
api.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("WEB_ORIGIN", "http://localhost:5173").rstrip("/")],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Gateway:
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] == "/mcp":
            scheme, _, raw = (
                Request(scope).headers.get("authorization", "").partition(" ")
            )
            try:
                user = validate(raw if scheme.lower() == "bearer" else "")
            except HTTPException:
                return await JSONResponse(
                    {"error": "UNAUTHORIZED"},
                    401,
                    headers={"WWW-Authenticate": "Bearer"},
                )(scope, receive, send)
            marker = owner.set(user)
            try:
                return await transport(scope, receive, send)
            finally:
                owner.reset(marker)
        return await api(scope, receive, send)


app = Gateway()


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Search(Input):
    query: str = ""
    city: str = ""
    cuisine: str = ""
    dish_name: str = ""
    min_price: int | None = None
    max_price: int | None = None
    budget: int | None = None
    spice: int | None = None
    max_spice: int | None = None
    min_rating: float | None = None
    max_eta: int | None = None
    diet: Diet | None = None
    allergens: list[str] = []
    jain: bool = False
    available: bool = True


class Menu(Search):
    restaurant_id: str


class Change(Input):
    dish_id: str = ""
    quantity: int = Field(1, strict=True)
    action: Literal["add", "set", "remove", "swap", "clear"] = "add"
    replace_id: str | None = None


class Confirm(Input):
    confirmation_id: str = ""


class Place(Confirm):
    idempotency_key: str | None = None


class Track(Input):
    order_id: str


class Cancel(Track):
    reason: str = ""


class Budget(Input):
    budget: int


class Optimize(Search):
    quantity: int = Field(1, ge=1, le=20, strict=True)


tools = dict(
    meal=Search,
    optimize_cart=Optimize,
    similar=Search,
    search_restaurants=Search,
    get_menu=Menu,
    add_to_cart=Change,
    view_cart=Input,
    preview_order=Input,
    place_order=Place,
    track_order=Track,
    cancel_order=Cancel,
    set_budget=Budget,
    approve_high_value=Confirm,
    history=Input,
    usual=Search,
)


def register(name, model):
    import inspect

    def tool(**args):
        return run(owner.get(), name, **model(**args).model_dump())

    tool.__name__ = name
    tool.__signature__ = inspect.signature(model).replace(
        return_annotation=outputs[name]
    )
    tool.__annotations__ = {k: v.annotation for k, v in model.model_fields.items()} | {
        "return": outputs[name]
    }
    registered.append(
        (
            tool,
            {
                "search_restaurants": "Search eligible dishes. query is literal name substring only. spice is minimum heat 0-3. max_eta in minutes. budget includes delivery.",
                "add_to_cart": "Change cart. add increments, set assigns quantity, swap replaces replace_id with dish_id, remove deletes dish_id, clear empties cart.",
            }.get(name, name.replace("_", " "))
            + ". Prices in INR. ETA in minutes.",
        )
    )

    def route(body: model, u=Depends(who)):
        return run(u, name, **body.model_dump())

    api.post("/api/" + name, name=name)(route)


for name, model in tools.items():
    register(name, model)


@api.get("/health")
def health():
    return {"ok": True}


@api.get("/ready")
def ready():
    with engine.connect() as db:
        if not db.scalar(select(dishes.c.id).limit(1)):
            raise HTTPException(503, "EMPTY_CATALOGUE")
        return {"ready": True}


@api.get("/api/restaurants/{restaurant_id}")
def detail(restaurant_id: str, u=Depends(who)):
    return run(u, "get_menu", restaurant_id=restaurant_id)


from . import chat


@api.get("/api/track/{order_id}")
async def live(order_id: str, u=Depends(who), h=Depends(bearer)):
    import asyncio

    async def generate():
        last = None
        while True:
            try:
                await asyncio.to_thread(validate, h.credentials)
            except HTTPException:
                return
            row = await asyncio.to_thread(run, u, "track_order", order_id=order_id)
            if row.get("error"):
                yield chat.event("error", row)
                return
            if last != row["status"]:
                yield chat.event("status", row)
                last = row["status"]
            if last in ("CANCELLED", "DELIVERED"):
                return
            await asyncio.sleep(2)

    return chat.StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"},
    )


@api.delete("/api/preferences")
def forget(u=Depends(who)):
    import time

    with tx() as db:
        db.execute(prefs.delete().where(prefs.c.owner == u))
        db.execute(prefs.insert().values(owner=u, data={"since": time.time()}))
    return {"ok": True}


from .recommend import Favorites


@api.get("/api/preferences")
def view_memory(u=Depends(who)):
    return run(u, "preferences")


@api.put("/api/preferences")
def save_memory(body: Favorites, u=Depends(who)):
    with tx() as db:
        db.execute(select(carts).where(carts.c.owner == u).with_for_update())
        data = db.scalar(select(prefs.c.data).where(prefs.c.owner == u)) or {}
        db.execute(prefs.delete().where(prefs.c.owner == u))
        db.execute(
            prefs.insert().values(owner=u, data={**data, "explicit": body.model_dump()})
        )
    return run(u, "preferences")


from . import groups

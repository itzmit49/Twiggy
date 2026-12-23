import asyncio, json, os, re
from typing import TypedDict
from pathlib import Path
import httpx
from mcp import ClientSession
from jsonschema import Draft202012Validator
from mcp.client.streamable_http import streamable_http_client
from langgraph.graph import StateGraph, START, END
from fastapi.responses import StreamingResponse
from .auth import *


class Turn(BaseModel):
    session: str = ""
    text: str = Field(default="", max_length=2000)
    action: str = ""
    args: dict = {}
    dictated: bool = False


class State(TypedDict):
    history: list
    pending: dict
    done: bool


def event(kind, data):
    return "event: " + kind + "\ndata: " + json.dumps(data, ensure_ascii=False) + "\n\n"


def owned(db, u, sid):
    row = db.execute(
        select(sessions).where(sessions.c.owner == u, sessions.c.id == sid)
    ).first()
    if not row:
        raise HTTPException(404)
    return row


@api.get("/api/sessions")
def listing(u=Depends(who)):
    with engine.connect() as db:
        return [
            dict(x)
            for x in db.execute(
                select(sessions.c.id, sessions.c.created)
                .where(sessions.c.owner == u)
                .order_by(sessions.c.created.desc())
            ).mappings()
        ]


@api.get("/api/sessions/{sid}")
def conversation(sid: str, u=Depends(who)):
    with engine.connect() as db:
        owned(db, u, sid)
        return [
            dict(x)
            for x in db.execute(
                select(messages.c.role, messages.c.body)
                .where(messages.c.session == sid)
                .order_by(messages.c.created)
            ).mappings()
        ]


async def agent(t, u, raw, state, emit):
    url = os.getenv("MCP_URL", "http://127.0.0.1:8000/mcp")
    async with (
        httpx.AsyncClient(
            headers={"Authorization": "Bearer " + raw}, timeout=20
        ) as http,
        streamable_http_client(url, http_client=http) as (read, write, _),
        ClientSession(read, write) as client,
    ):
        await client.initialize()
        specs = (await client.list_tools()).tools
        allowed = {x.name for x in specs} - {"place_order", "approve_high_value"}
        pending = state["pending"]
        text = t.text.strip().lower().rstrip("!.")
        approved = text in (
            "ऑर्डर पक्का करो",
            "confirm order",
            "yes, place the order",
            "place the order",
            "haan, order confirm karo",
        )
        if t.action and t.action not in allowed:
            emit("tool_error", "FORBIDDEN")
            return state
        if text in {
            "yes",
            "yeah",
            "yep",
            "ok",
            "okay",
            "haan",
            "ha",
            "हाँ",
            "हां",
            "sure",
        }:
            if pending:
                emit("confirmation_required", pending)
            emit(
                "text_delta",
                "Choose Confirm order to buy the reviewed items."
                if pending
                else "Review your cart first.",
            )
            return state
        if t.dictated and (approved or text == "approve high value"):
            if pending:
                emit("confirmation_required", pending)
            emit("text_delta", "Use the review controls to confirm a purchase.")
            return state
        if approved or text == "approve high value":
            if not pending:
                emit("text_delta", "Review your cart first.")
                return state
            if pending["high_value_required"]:
                if text != "approve high value":
                    emit(
                        "text_delta",
                        "This total exceeds ₹2,000. Choose Approve high value first.",
                    )
                    return state
                t.action = "approve_high_value"
            elif approved:
                t.action = "place_order"
            else:
                return state
            t.args = {"confirmation_id": pending["confirmation_id"]}
        else:
            state["pending"] = {}
        if not t.action and not os.getenv("GEMINI_API_KEY"):
            emit(
                "text_delta",
                "Gemini is offline. Use Browse, cart controls and Review to order.",
            )
            return state
        profile = me(u)
        for key in ["address", "name", "lat", "lon"]:
            profile.pop(key, None)

        text = re.sub(r"\b(\d+)\s*(?:ke|k)\s*andar\b", r"under \1", text)
        # Persist unambiguous whole-rupee ceilings before model-selected operations.
        ceiling = re.search(
            r"\b(under|below|within|at most|budget(?: of)?|up to)\s*(?:\u20b9|rs\.?|inr)?\s*(\d+)\b(?![.,]\d)(?!\s*(?:minutes?|mins?|hours?|km)\b)",
            text,
        )
        if (
            not t.action
            and ceiling
            and not re.search(r"\b(each|per item|per dish)\b", text)
        ):
            amount = int(ceiling[2]) - int(ceiling[1] in ("under", "below"))
            emit("tool_start", "set_budget")
            answer = await client.call_tool("set_budget", {"budget": amount})
            current = answer.structuredContent or {"error": "INVALID_ARGUMENTS"}
            if "error" in current:
                emit("tool_error", current["error"])
                return state
            emit("cart_updated", current)
            state["history"].append({"set_budget": current})

        seen = set()
        corrections = 0
        validators = {x.name: Draft202012Validator(x.inputSchema) for x in specs}
        clarify = bool(
            len(state["history"]) == 1
            and re.fullmatch(
                r"(?:please )?(?:add|order|remove|swap) (?:it|that|this)(?: please)?",
                text,
            )
        )

        async def step(s):
            nonlocal corrections
            name, args = t.action, t.args
            if not name:
                from google import genai
                from google.genai import types

                decl = [
                    types.FunctionDeclaration(
                        name=x.name,
                        description=x.description,
                        parameters_json_schema=x.inputSchema,
                    )
                    for x in specs
                    if x.name in allowed and x.name != "set_budget"
                ]
                # Limit historical inputs, keeping IDs, quantities and current constraints.
                recent = []
                for entry in s["history"][-10:]:
                    item = {}
                    for label, value in entry.items():
                        if isinstance(value, dict):
                            value = {
                                k: v
                                for k, v in value.items()
                                if k
                                not in (
                                    "timeline",
                                    "cart_id",
                                    "version",
                                    "safe",
                                    "within_budget",
                                )
                            }
                            if "dishes" in value:
                                value["dishes"] = value["dishes"][:8]
                        item[label] = value
                    recent.append(item)
                context = json.dumps(
                    {
                        "profile": profile,
                        "recent_turns": recent,
                        "current_request": t.text,
                        "instruction": "Ask exactly one question to identify the dish. No item has been selected."
                        if clarify
                        else "Respond to current_request using completed results.",
                        "completed_this_turn": list(seen),
                    },
                    ensure_ascii=False,
                )
                async with genai.Client(
                    api_key=os.environ["GEMINI_API_KEY"],
                    http_options=types.HttpOptions(
                        retry_options=types.HttpRetryOptions(
                            attempts=3,
                            initial_delay=1,
                            max_delay=4,
                            http_status_codes=[429, 500, 502, 503, 504],
                        )
                    ),
                ).aio as ai:
                    stream = await ai.models.generate_content_stream(
                        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
                        contents=context,
                        config=types.GenerateContentConfig(
                            temperature=0.1,
                            system_instruction=Path(__file__)
                            .with_name("prompt.txt")
                            .read_text(encoding="utf-8-sig"),
                            tools=None
                            if clarify
                            else [types.Tool(function_declarations=decl)],
                            automatic_function_calling={"disable": True},
                        ),
                    )
                    m = None
                    wording = []
                    async for chunk in stream:
                        if chunk.usage_metadata:
                            m = chunk.usage_metadata
                        if chunk.function_calls and not clarify and not name:
                            call = chunk.function_calls[0]
                            name, args = call.name, dict(call.args or {})
                        elif chunk.text and not name:
                            wording.append(chunk.text)
                if m:
                    emit(
                        "usage",
                        dict(
                            input=m.prompt_token_count or 0,
                            output=m.candidates_token_count or 0,
                            thoughts=m.thoughts_token_count or 0,
                        ),
                    )
                if not name or name not in allowed:
                    # Only the successful placement path can announce a purchase.
                    if not seen:
                        question = "".join(wording).strip()
                        if (
                            question.endswith(("?", "？"))
                            and len(question) < 240
                            and not re.search(
                                r"plac|confirm|success|order|book|buy|purchas|ऑर्डर|पक्का|भेज|हो गया|कर दिया",
                                question,
                                re.I,
                            )
                        ):
                            emit("text_delta", question)
                        else:
                            emit(
                                "text_delta",
                                "Which dish or cart change would you like?",
                            )
                    return {"done": True}
                errors = list(validators[name].iter_errors(args))
                if errors:
                    if corrections >= 1:
                        emit("tool_error", "INVALID_ARGUMENTS")
                        return {"done": True}
                    corrections += 1
                    # Ask for corrected input before any request is sent. Never drop a constraint.
                    issues = [
                        {"field": list(e.path), "rule": e.validator} for e in errors
                    ]
                    return {
                        "done": False,
                        "history": s["history"]
                        + [
                            {
                                "validation": dict(
                                    tool=name,
                                    issues=issues,
                                    instruction="Correct the tool arguments using only declared fields. Keep all user constraints. Use arrays for allergens and integer spice 0-3. No action was executed.",
                                )
                            }
                        ],
                    }
                if name == "set_budget":
                    return {"done": True}
                if name == "cancel_order" and not re.search(r"\bcancel\b", text):
                    emit("text_delta", "Please explicitly request cancellation.")
                    return {"done": True}
                if name in ("search_restaurants", "get_menu", "optimize_cart"):
                    if re.search(r"\bspicy\b", text) and "less spicy" not in text:
                        args["spice"] = max(args.get("spice") or 0, 2)
                    eta_limit = re.search(
                        r"\b(within|under|below|in|at most)\s*(\d+)\s*min", text
                    )
                    if eta_limit:
                        limit = int(eta_limit[2]) - int(
                            eta_limit[1] in ("under", "below")
                        )
                        args["max_eta"] = min(limit, args.get("max_eta") or limit)
                key = json.dumps([name, args], sort_keys=True)
                if key in seen:
                    emit(
                        "text_delta",
                        "I stopped before repeating the same action. Please review the current results.",
                    )
                    return {"done": True}
                seen.add(key)
            emit("tool_start", name)
            result = await client.call_tool(name, args)
            data = result.structuredContent or {"error": "INVALID_ARGUMENTS"}
            if "error" in data:
                emit("tool_error", data["error"])
                return {"done": True, "pending": {}}
            emit("tool_result", dict(name=name, data=data))
            pending = s["pending"]
            if name == "preview_order":
                pending = data
                emit("confirmation_required", data)
            if name == "approve_high_value":
                pending = dict(pending, high_value_required=False)
                emit("confirmation_required", pending)
            if name == "place_order":
                pending = {}
                if not data.get("order_id") or not data.get("status"):
                    emit("tool_error", "ORDER_STATUS_UNKNOWN")
                    return {"done": True, "pending": {}}
                emit("order_placed", data)
                emit(
                    "text_delta",
                    f"Order placed at {data['restaurant']} for ₹{data['total']}.",
                )
            elif not t.action:
                if "dishes" in data:
                    emit(
                        "text_delta",
                        f"Found {len(data['dishes'])} eligible options. "
                        if data["dishes"]
                        else "No matches within those limits. ",
                    )
                elif data.get("order_id"):
                    emit(
                        "text_delta",
                        f"Delivery status — {data['status'].replace('_', ' ').lower()}. ",
                    )
                elif "total" in data:
                    emit(
                        "text_delta",
                        f"Cart total ₹{data['total']} including delivery. ",
                    )
            if name in ("add_to_cart", "set_budget", "place_order"):
                emit("cart_updated", data)
            safe = {
                k: v
                for k, v in data.items()
                if k not in ("address", "confirmation_id", "orders")
            }
            if name in ("add_to_cart", "set_budget", "place_order"):
                # Checkpoint a successful write before requesting any further model output.
                checkpoint = {
                    **s,
                    "history": (s["history"] + [{name: safe}])[-24:],
                    "pending": {},
                }
                with tx() as db:
                    db.execute(
                        sessions.update()
                        .where(sessions.c.id == t.session, sessions.c.owner == u)
                        .values(state=checkpoint)
                    )
            if name == "history":
                safe["orders"] = [
                    {
                        k: v
                        for k, v in row.items()
                        if k in ("order_id", "items", "status", "total", "restaurant")
                    }
                    for row in data["orders"][:5]
                ]
            return dict(
                history=s["history"] + [{name: safe}],
                pending=pending,
                done=bool(
                    t.action
                    or pending
                    or name
                    in (
                        "track_order",
                        "cancel_order",
                        "history",
                        "usual",
                        "similar",
                        "meal",
                        "optimize_cart",
                    )
                    or (
                        name in ("search_restaurants", "get_menu")
                        and bool(data.get("dishes"))
                        and not re.search(
                            r"\b(add|swap|replace|order|karo|aur|checkout)\b|जोड़|बदल",
                            text,
                        )
                    )
                    or (
                        name == "add_to_cart"
                        and not re.search(r"\b(and|aur|then|also|checkout)\b", text)
                    )
                ),
            )

        graph = StateGraph(State)
        graph.add_node("decide", step)
        graph.add_edge(START, "decide")
        graph.add_conditional_edges("decide", lambda s: END if s["done"] else "decide")
        return await graph.compile().ainvoke(state, config={"recursion_limit": 7})


@api.post("/api/chat")
async def chat(t: Turn, u=Depends(who), h=Depends(bearer)):
    with tx() as db:
        if t.session:
            state = owned(db, u, t.session).state
            # An interrupted or failed turn cannot leave stale consent active.
            db.execute(
                sessions.update()
                .where(sessions.c.id == t.session)
                .values(state={**state, "pending": {}})
            )
        else:
            t.session = uid()
            state = {"history": [], "pending": {}, "done": False}
            db.execute(sessions.insert().values(id=t.session, owner=u, state=state))
        body = t.text or t.action
        state["history"].append({"user": body})
        db.execute(messages.insert().values(session=t.session, role="user", body=body))

    async def stream():
        q = asyncio.Queue()
        output = []

        def emit(kind, data):
            if kind == "text_delta":
                output.append(data)
            if kind == "tool_result":
                output.append(data["name"].replace("_", " ") + " ✓ ")
            if kind == "tool_error":
                output.append(str(data))
            q.put_nowait(event(kind, data))

        async def work():
            try:
                result = await asyncio.wait_for(
                    agent(t, u, h.credentials, state, emit), 65
                )
                result["history"] = (
                    result["history"] + [{"assistant": "".join(output)}]
                )[-24:]
                with tx() as db:
                    db.execute(
                        sessions.update()
                        .where(sessions.c.id == t.session)
                        .values(state=result)
                    )
                    db.execute(
                        messages.insert().values(
                            session=t.session, role="assistant", body="".join(output)
                        )
                    )
            except Exception as error:

                def causes(exc):
                    return [exc] + [
                        cause
                        for nested in getattr(exc, "exceptions", [])
                        for cause in causes(nested)
                    ]

                if any(
                    "429" in str(item) or "RESOURCE_EXHAUSTED" in str(item)
                    for item in causes(error)
                ):
                    emit(
                        "tool_error",
                        "Gemini rate limit reached. Try again later or use the cart controls.",
                    )
                    return
                emit(
                    "tool_error",
                    "Request interrupted. Check the cart and orders before retrying.",
                )
            finally:
                q.put_nowait(None)

        task = asyncio.create_task(work())
        yield event("message_start", t.session)
        try:
            while (chunk := await q.get()) is not None:
                yield chunk
            yield event("message_end", True)
        finally:
            task.cancel()

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@api.post("/api/sessions/{sid}/dismiss")
def dismiss(sid: str, u=Depends(who)):
    with tx() as db:
        state = owned(db, u, sid).state
        db.execute(
            sessions.update()
            .where(sessions.c.id == sid)
            .values(state={**state, "pending": {}})
        )
    return {"ok": True}

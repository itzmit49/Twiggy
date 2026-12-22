import time, secrets, jwt, threading
from argon2 import PasswordHasher
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.security import HTTPBearer
from pydantic import ConfigDict
from .db import *

api = FastAPI()
from dotenv import load_dotenv

load_dotenv()
if os.getenv("TWIGGY_PRODUCTION") == "1" and (
    len(os.getenv("JWT_SECRET", "")) < 32 or engine.dialect.name != "postgresql"
):
    raise RuntimeError("Production requires a persistent secret and PostgreSQL")
secret = os.getenv("JWT_SECRET") or secrets.token_hex(32)
hasher = PasswordHasher()
bearer = HTTPBearer(auto_error=False)
rates = {}
lock = threading.Lock()


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    diet: Diet
    allergens: list[str] = Field(max_length=50)
    city: str = Field(min_length=1)
    budget: int = Field(strict=True, gt=0, le=1000000)
    name: str = "Guest"
    address: str = "Development pickup"
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)


class Credentials(BaseModel):
    email: str = Field(pattern=r"^[^@ ]+@[^@ ]+[.][^@ ]+$")
    password: str = Field(min_length=8, max_length=128)


class Signup(Credentials):
    profile: Profile


def limit(req: Request):
    key = (req.client.host, req.url.path, int(time.time() / 60))
    with lock:
        if rates and next(iter(rates))[2] != key[2]:
            rates.clear()
        rates[key] = rates.get(key, 0) + 1
        if rates[key] > (300 if key[1].endswith("/token") else 20):
            raise HTTPException(429)


def token(owner, epoch=0):
    return {
        "token": jwt.encode(
            dict(sub=owner, epoch=epoch, exp=int(time.time()) + 3600),
            secret,
            algorithm="HS256",
        )
    }


def validate(raw):
    try:
        p = jwt.decode(
            raw,
            secret,
            algorithms=["HS256"],
            options={"require": ["sub", "epoch", "exp"]},
        )
        with engine.connect() as db:
            if (
                db.scalar(select(users.c.epoch).where(users.c.id == p["sub"]))
                == p["epoch"]
            ):
                return p["sub"]
    except jwt.InvalidTokenError:
        pass
    raise HTTPException(401, "UNAUTHORIZED")


def who(h=Depends(bearer)):
    return validate(h.credentials if h else "")


def create(profile, email=None, password=None):
    owner = uid()
    with tx() as db:
        try:
            db.execute(
                users.insert().values(
                    id=owner,
                    email=email or owner + "@eval.invalid",
                    password=hasher.hash(password) if password else "!",
                )
            )
        except exc.IntegrityError:
            raise HTTPException(409)
        db.execute(profiles.insert().values(owner=owner, data=profile.model_dump()))
        db.execute(carts.insert().values(owner=owner))
    return token(owner)


@api.post("/api/eval/token", dependencies=[Depends(limit)])
def evaluate(p: Profile):
    return create(p)


@api.post("/api/signup", dependencies=[Depends(limit)])
def signup(c: Signup):
    return create(c.profile, c.email.lower(), c.password)


@api.post("/api/login", dependencies=[Depends(limit)])
def login(c: Credentials):
    with engine.connect() as db:
        u = db.execute(select(users).where(users.c.email == c.email.lower())).first()
    try:
        hasher.verify(u.password, c.password)
    except Exception:
        raise HTTPException(401)
    return token(u.id, u.epoch)


@api.post("/api/logout")
def logout(u=Depends(who)):
    with tx() as db:
        db.execute(
            users.update().where(users.c.id == u).values(epoch=users.c.epoch + 1)
        )
    return {"ok": True}


@api.get("/api/me")
def me(u=Depends(who)):
    with engine.connect() as db:
        return db.scalar(select(profiles.c.data).where(profiles.c.owner == u))


@api.put("/api/me")
def update_profile(p: Profile, u=Depends(who)):
    with tx() as db:
        db.execute(
            carts.update().where(carts.c.owner == u).values(version=carts.c.version + 1)
        )
        db.execute(
            profiles.update().where(profiles.c.owner == u).values(data=p.model_dump())
        )
    return p

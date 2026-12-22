from backend.app.auth import *
from fastapi.testclient import TestClient

client = TestClient(api)
p = dict(diet="veg", allergens=["peanuts"], city="Bangalore", budget=500)


def test_auth():
    tokens = set()
    for diet in ["veg", "veg", "jain", "eggetarian", "nonveg"]:
        result = client.post("/api/eval/token", json=dict(p, diet=diet)).json()
        assert set(result) == {"token"}
        tokens.add(result["token"])
        assert (
            client.get(
                "/api/me", headers={"Authorization": "Bearer " + result["token"]}
            ).json()["diet"]
            == diet
        )
    assert len(tokens) == 5
    c = dict(email="a@example.org", password="abc123456")
    assert client.post("/api/signup", json=dict(c, profile=p)).status_code == 200
    h = {"Authorization": "Bearer " + client.post("/api/login", json=c).json()["token"]}
    assert client.post("/api/logout", headers=h).status_code == 200
    assert client.get("/api/me", headers=h).status_code == 401
    assert client.post("/api/eval/token", json=dict(p, user_id="x")).status_code == 422
    with engine.connect() as db:
        assert len(db.execute(select(dishes)).all()) == 10

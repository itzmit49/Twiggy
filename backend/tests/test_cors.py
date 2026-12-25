import os
import subprocess
import sys


def test_signup_preflight_with_trailing_slash():
    # Import the app in isolation because middleware reads WEB_ORIGIN at startup.
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)
for origin, status in [("https://shop.example", 200), ("https://other.example", 400)]:
    response = client.options("/api/signup", headers={
        "Origin": origin,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    assert response.status_code == status, response.text
    expected = origin if status == 200 else None
    assert response.headers.get("access-control-allow-origin") == expected
""",
        ],
        env=dict(os.environ, WEB_ORIGIN="https://shop.example/"),
        check=True,
    )

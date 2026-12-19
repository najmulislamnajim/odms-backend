"""Every route must answer 401 without a token, except the ones that are public on purpose.

A new endpoint that forgets its login check makes this test fail.
"""
import re

import pytest
from fastapi.testclient import TestClient

from app.main import app

# (method, path) pairs that are public on purpose
PUBLIC_ROUTES = {
    ("GET", "/"),
    ("GET", "/health"),
    ("POST", "/api/v1/app/auth/login"),
    ("POST", "/api/v1/app/auth/refresh"),
    ("POST", "/api/v1/app/auth/logout"),
    ("POST", "/api/v1/panel/auth/login"),
    ("POST", "/api/v1/panel/auth/refresh"),
    ("POST", "/api/v1/panel/auth/logout"),
}


def _all_routes() -> list[tuple[str, str]]:
    """Every (method, path) the app serves, read from its OpenAPI schema."""
    return [
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        for method in operations
    ]


@pytest.mark.parametrize("method,path", [r for r in _all_routes() if r not in PUBLIC_ROUTES])
def test_route_needs_login(method: str, path: str):
    # Fill path parameters like {customer_id} with a dummy value
    url = re.sub(r"\{[^}]+\}", "1", path)
    response = TestClient(app).request(method, url)
    assert response.status_code == 401, f"{method} {path} answered {response.status_code} without a token"
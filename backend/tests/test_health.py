from __future__ import annotations

import httpx
import pytest_asyncio

from app.core.db import get_session
from app.main import app


@pytest_asyncio.fixture
async def client(session):
    async def override():
        yield session

    app.dependency_overrides[get_session] = override
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http
    app.dependency_overrides.clear()


async def test_health_is_ok(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


async def test_health_db_proves_vector_and_fts(client):
    response = await client.get("/health/db")
    assert response.status_code == 200
    body = response.json()
    assert body["db"] == "ok"
    assert body["vectors"] == "ok"
    assert body["fts"] == "ok"


async def test_unknown_route_uses_the_error_shape(client):
    response = await client.get("/nope")
    assert response.status_code == 404
    body = response.json()
    assert set(body) == {"code", "message", "details"}

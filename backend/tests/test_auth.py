from __future__ import annotations

import httpx
import pytest_asyncio

from app.core.db import get_session
from app.main import app
from tests.factories import make_user


@pytest_asyncio.fixture
async def client(session):
    async def override():
        yield session

    app.dependency_overrides[get_session] = override
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http
    app.dependency_overrides.clear()


async def test_login_returns_a_token_and_the_profile(client, session):
    await make_user(session, "engineer1@demo.com", "engineer")
    await session.commit()

    response = await client.post(
        "/auth/login", json={"email": "engineer1@demo.com", "password": "Demo@1234"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "engineer"
    assert body["access_token"]


async def test_wrong_password_is_rejected_without_revealing_which_part_failed(client, session):
    await make_user(session, "engineer1@demo.com", "engineer")
    await session.commit()

    response = await client.post(
        "/auth/login", json={"email": "engineer1@demo.com", "password": "wrong"}
    )
    assert response.status_code == 401
    assert response.json()["message"] == "Email or password is incorrect"

    unknown = await client.post(
        "/auth/login", json={"email": "ghost@demo.com", "password": "wrong"}
    )
    assert unknown.status_code == 401
    assert unknown.json()["message"] == response.json()["message"]


async def test_me_requires_a_token(client):
    response = await client.get("/auth/me")
    assert response.status_code == 401

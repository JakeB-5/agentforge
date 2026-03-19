"""Basic API tests using SQLite for test isolation."""
import os

# Override DB before importing app
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test.db"

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.database import engine, Base


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    res = await client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_signup_and_login(client: AsyncClient):
    # Signup
    res = await client.post("/api/v1/auth/signup", json={
        "email": "test@example.com",
        "name": "Test User",
        "password": "password123",
    })
    assert res.status_code == 201
    token = res.json()["access_token"]
    assert token

    # Login
    res = await client.post("/api/v1/auth/login", json={
        "email": "test@example.com",
        "password": "password123",
    })
    assert res.status_code == 200
    assert res.json()["access_token"]

    # Me
    res = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_agent_crud(client: AsyncClient):
    # Signup first
    res = await client.post("/api/v1/auth/signup", json={
        "email": "agent@test.com",
        "name": "Agent User",
        "password": "password123",
    })
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Get workspaces
    res = await client.get("/api/v1/workspaces", headers=headers)
    assert res.status_code == 200
    workspaces = res.json()
    assert len(workspaces) > 0
    ws_id = workspaces[0]["id"]

    # Create agent
    res = await client.post(f"/api/v1/workspaces/{ws_id}/agents", headers=headers, json={
        "name": "Test Agent",
        "description": "A test agent",
        "model": "demo",
    })
    assert res.status_code == 201
    agent = res.json()
    assert agent["name"] == "Test Agent"
    agent_id = agent["id"]

    # List agents
    res = await client.get(f"/api/v1/workspaces/{ws_id}/agents", headers=headers)
    assert res.status_code == 200
    assert len(res.json()) == 1

    # Get agent
    res = await client.get(f"/api/v1/workspaces/{ws_id}/agents/{agent_id}", headers=headers)
    assert res.status_code == 200
    assert res.json()["name"] == "Test Agent"

    # Update agent
    res = await client.patch(f"/api/v1/workspaces/{ws_id}/agents/{agent_id}", headers=headers, json={
        "name": "Updated Agent",
    })
    assert res.status_code == 200
    assert res.json()["name"] == "Updated Agent"

    # Delete agent
    res = await client.delete(f"/api/v1/workspaces/{ws_id}/agents/{agent_id}", headers=headers)
    assert res.status_code == 204

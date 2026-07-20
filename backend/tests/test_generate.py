"""
Smoke tests for the generation endpoint.
Run with: pytest backend/tests/
"""
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_generate_html():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/generate",
            json={"prompt": "Build a minimal portfolio website.", "project_type": "html"},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert len(data["project"]["files"]) > 0
    assert data["project"]["project_type"] == "html"


@pytest.mark.asyncio
async def test_generate_react():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/generate",
            json={"prompt": "Build a React dashboard.", "project_type": "react"},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["project"]["framework"] != ""


@pytest.mark.asyncio
async def test_generate_invalid_prompt():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/generate",
            json={"prompt": "hi", "project_type": "html"},
        )
    # Should fail validation (min_length=10)
    assert resp.status_code == 422

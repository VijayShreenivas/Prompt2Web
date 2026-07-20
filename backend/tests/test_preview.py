"""
Preview endpoints test suite.
"""
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.config import settings
from pathlib import Path
import shutil

@pytest.mark.asyncio
async def test_preview_endpoints_not_found():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Request for non-existent project should return 404
        resp = await client.post("/api/v1/project/nonexistent/preview/start")
        assert resp.status_code == 404

@pytest.mark.asyncio
async def test_preview_endpoints_success():
    project_id = "test_preview_123"
    project_dir = Path(settings.GENERATED_DIR) / project_id
    project_dir.mkdir(parents=True, exist_ok=True)
    
    # Write a dummy package.json to pass basic directory validations
    (project_dir / "package.json").write_text("{}", encoding="utf-8")
    
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Test start preview endpoint
            start_resp = await client.post(f"/api/v1/project/{project_id}/preview/start")
            assert start_resp.status_code == 200
            start_data = start_resp.json()
            assert start_data["project_id"] == project_id
            assert "status" in start_data
            assert "port" in start_data
            assert "logs" in start_data
            assert "error" in start_data
            
            # Test get status preview endpoint
            status_resp = await client.get(f"/api/v1/project/{project_id}/preview/status")
            assert status_resp.status_code == 200
            status_data = status_resp.json()
            assert status_data["project_id"] == project_id
            assert "status" in status_data
            assert "port" in status_data
            assert "logs" in status_data
            assert "error" in status_data
            
            # Test stop preview endpoint
            stop_resp = await client.post(f"/api/v1/project/{project_id}/preview/stop")
            assert stop_resp.status_code == 200
            assert stop_resp.json() == {"status": "ok"}
    finally:
        # Clean up testing workspace directories with dynamic safety delay
        if project_dir.exists():
            import time
            time.sleep(0.3)
            shutil.rmtree(project_dir, ignore_errors=True)

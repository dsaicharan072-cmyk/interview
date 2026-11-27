import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_live_endpoint(client: AsyncClient):
    """Verify /health/live returns 200 alive."""
    res = await client.get("/health/live")
    assert res.status_code == 200
    assert res.json()["status"] == "alive"


@pytest.mark.asyncio
async def test_health_ready_endpoint(client: AsyncClient):
    """Verify /health/ready returns 200 ready and reports database connectivity."""
    res = await client.get("/health/ready")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ready"
    assert data["database"] == "connected"
    assert data["mock_mode"] is True

from unittest.mock import AsyncMock, patch
import pytest
from app.mcp.client import safe_tool_call

@pytest.mark.integration
@pytest.mark.asyncio
async def test_safe_tool_call_converts_provider_failure_to_unavailable():
    with patch("app.mcp.client.call_mcp_tool", new=AsyncMock(side_effect=TimeoutError())):
        result = await safe_tool_call("get_current_weather", {"city":"Tokyo"})
    assert result["available"] is False
    assert "unavailable" in result["message"].lower()

@pytest.mark.integration
@pytest.mark.asyncio
async def test_safe_tool_call_returns_success_payload_unchanged():
    expected = {"city":"Tokyo","temperature_c":20}
    with patch("app.mcp.client.call_mcp_tool", new=AsyncMock(return_value=expected)):
        assert await safe_tool_call("get_current_weather", {}) == expected

import pytest
from unittest.mock import AsyncMock, patch
from app.mcp.client import call_mcp_tool

@pytest.mark.asyncio
async def test_missing_mcp_tool_returns_clear_error():
    with patch("app.mcp.client.get_mcp_tools", new=AsyncMock(return_value=[])):
        with pytest.raises(ValueError, match="not configured or unavailable"):
            await call_mcp_tool("missing_tool", {})

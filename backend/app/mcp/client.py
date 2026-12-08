"""Lazy, configurable MCP adapter with spans around discovery and tool execution."""
import logging
import time
from app.core.config import get_settings
from app.core.observability import observe_span, record_event
from langchain_mcp_adapters.client import MultiServerMCPClient

logger = logging.getLogger(__name__)
_client = None
_tools = None

async def get_mcp_tools():

    global _clients, _tools

    settings = get_settings()

    if not settings.enable_external_mcp:
        logger.info("External MCP integration is disabled.")
        return []

    if _tools is not None:
        return _tools

    discovered_tools = []
    _clients = []

    # Configure all available MCP servers
    servers = {}

    # Tavily MCP
    if settings.tavily_api_key:
        servers["tavily"] = {
            "transport": "streamable_http",
            "url": (
                f"https://mcp.tavily.com/mcp/"
                f"?tavilyApiKey={settings.tavily_api_key}"
            )
        }

    # Aviationstack MCP
    if settings.aviation_stack_api_key:
        servers["aviationstack"] = {
            "transport": "stdio",
            "command": settings.mcp_aviation_command,
            "args": [
                x.strip()
                for x in settings.mcp_aviation_args.split(",")
                if x.strip()
            ],
            "env": {
                "AVIATION_STACK_API_KEY":
                    settings.aviation_stack_api_key
            }
        }

    # Weather MCP
    if settings.openweather_api_key:
        servers["weather"] = {
            "transport": "stdio",
            "command": settings.mcp_weather_command,
            "args": [
                x.strip()
                for x in settings.mcp_weather_args.split(",")
                if x.strip()
            ],
            "env": {
                "OPENWEATHER_API_KEY":
                    settings.openweather_api_key
            }
        }

    if not servers:
        logger.warning("No MCP servers configured.")
        _tools = []
        return _tools

    # Connect to each server independently
    for server_name, server_config in servers.items():

        try:
            logger.info(
                "Connecting to MCP server: %s",
                server_name
            )

            with observe_span(f"mcp.connect.{server_name}"):

                client = MultiServerMCPClient({
                    server_name: server_config
                })

                server_tools = await client.get_tools()

                discovered_tools.extend(server_tools)
                _clients.append(client)

                logger.info(
                    "%s connected successfully. Discovered %d tools.",
                    server_name,
                    len(server_tools)
                )

                record_event(
                    "mcp.server.connected",
                    server=server_name,
                    tool_count=len(server_tools)
                )

        except Exception as e:

            logger.exception(
                "MCP server %s failed: %s",
                server_name,
                str(e)
            )

            record_event(
                "mcp.server.failed",
                server=server_name,
                error=str(e)
            )

            # Continue connecting to remaining MCP servers
            continue

    _tools = discovered_tools

    logger.info(
        "MCP initialization completed. Total tools discovered: %d",
        len(_tools)
    )

    record_event(
        "mcp.tools.discovered",
        count=len(_tools),
        servers=list(servers.keys())
    )

    return _tools

async def call_mcp_tool(name: str, args: dict | None = None):
    started = time.perf_counter()
    # Tool arguments can contain location and personal travel data: do not capture by default.
    with observe_span("mcp.tool.call", input_data=args, metadata={"mcp.tool": name}):
        tools = await get_mcp_tools()
        tool = next((item for item in tools if item.name == name), None)
        if tool is None:
            record_event("mcp.tool.unavailable", tool=name)
            raise ValueError(f"MCP tool '{name}' is not configured or unavailable")
        try:
            result = await tool.ainvoke(args or {})
            record_event("mcp.tool.completed", tool=name, duration_ms=round((time.perf_counter()-started)*1000))
            return result
        except Exception:
            logger.exception("MCP tool execution failed: %s", name)
            record_event("mcp.tool.failed", tool=name)
            raise

async def safe_tool_call(name: str, args: dict | None = None):
    try:
        return await call_mcp_tool(name, args)
    except Exception as exc:
        logger.warning("MCP tool %s unavailable: %s", name, type(exc).__name__)
        return {"available": False, "message": f"Live {name} data is currently unavailable."}

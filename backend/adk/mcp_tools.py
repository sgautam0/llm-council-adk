"""Build ADK McpToolset instances from settings."""

from __future__ import annotations

import logging
from typing import Any

from ..settings_store import McpServerConfig, get_mcp_servers

logger = logging.getLogger(__name__)


def build_mcp_toolsets() -> list[Any]:
    """Create McpToolset objects for enabled MCP servers."""
    servers = get_mcp_servers()
    if not servers:
        return []

    try:
        from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
        from google.adk.tools.mcp_tool.mcp_session_manager import (
            SseConnectionParams,
            StdioConnectionParams,
            StdioServerParameters,
            StreamableHTTPConnectionParams,
        )
    except ImportError as exc:
        logger.warning("MCP support unavailable (install mcp package): %s", exc)
        return []

    toolsets: list[Any] = []
    for server in servers:
        try:
            connection_params = _connection_params(
                server,
                StdioServerParameters=StdioServerParameters,
                StdioConnectionParams=StdioConnectionParams,
                SseConnectionParams=SseConnectionParams,
                StreamableHTTPConnectionParams=StreamableHTTPConnectionParams,
            )
            if connection_params is None:
                continue

            kwargs: dict[str, Any] = {"connection_params": connection_params}
            if server.tool_filter:
                kwargs["tool_filter"] = server.tool_filter
            if server.name:
                kwargs["tool_name_prefix"] = server.name.replace(" ", "_").lower()

            toolsets.append(McpToolset(**kwargs))
            logger.info("Loaded MCP server: %s (%s)", server.name, server.transport)
        except Exception as exc:
            logger.error("Failed to load MCP server %s: %s", server.name, exc)

    return toolsets


def _connection_params(server: McpServerConfig, **types: Any) -> Any:
    transport = server.transport.lower()

    if transport == "stdio":
        if not server.command:
            logger.warning("MCP server %s: stdio requires command", server.name)
            return None
        return types["StdioConnectionParams"](
            server_params=types["StdioServerParameters"](
                command=server.command,
                args=server.args or [],
                env=server.env or None,
            )
        )

    if transport == "sse":
        if not server.url:
            logger.warning("MCP server %s: sse requires url", server.name)
            return None
        return types["SseConnectionParams"](url=server.url)

    if transport in ("http", "streamable_http"):
        if not server.url:
            logger.warning("MCP server %s: http requires url", server.name)
            return None
        return types["StreamableHTTPConnectionParams"](url=server.url)

    logger.warning("Unknown MCP transport %s for %s", transport, server.name)
    return None

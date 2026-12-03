"""MCP 外部工具加载（配置来自 .env 的 MCP_SERVERS_JSON，未配置时返回空列表）"""

from __future__ import annotations

import json
import logging

from app.core.config import get_settings

logger = logging.getLogger(__name__)


async def load_mcp_tools() -> list:
    settings = get_settings()
    try:
        servers = json.loads(settings.mcp_servers_json or "[]")
    except json.JSONDecodeError:
        logger.warning("MCP_SERVERS_JSON 不是合法 JSON，已忽略")
        return []

    if not isinstance(servers, list) or not servers:
        return []

    config: dict[str, dict] = {}
    for server in servers:
        if not isinstance(server, dict):
            continue
        name = server.get("name")
        if not name:
            continue
        config[name] = {key: value for key, value in server.items() if key != "name"}

    if not config:
        return []

    try:
        from langchain_mcp_adapters.client import MultiServerMCPClient

        client = MultiServerMCPClient(config)
        tools = await client.get_tools()
        logger.info("已加载 MCP 工具 %s 个", len(tools))
        return tools
    except Exception:
        logger.warning("MCP 工具加载失败", exc_info=True)
        return []

"""LangGraph PostgreSQL Checkpointer：会话状态与长期记忆持久化"""

from __future__ import annotations

import logging

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_checkpointer: AsyncPostgresSaver | None = None
_context_manager = None


def get_checkpointer() -> AsyncPostgresSaver | None:
    return _checkpointer


def _to_psycopg_url(database_url: str) -> str:
    return database_url.replace("postgresql+asyncpg://", "postgresql://")


async def init_checkpointer() -> None:
    global _checkpointer, _context_manager
    settings = get_settings()
    _context_manager = AsyncPostgresSaver.from_conn_string(_to_psycopg_url(settings.database_url))
    _checkpointer = await _context_manager.__aenter__()
    await _checkpointer.setup()
    logger.info("LangGraph Checkpointer 已就绪")


async def close_checkpointer() -> None:
    global _checkpointer, _context_manager
    if _context_manager is not None:
        await _context_manager.__aexit__(None, None, None)
    _context_manager = None
    _checkpointer = None

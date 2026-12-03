"""健康检查路由"""

import asyncio

import httpx
from fastapi import APIRouter
from pymilvus import connections
from sqlalchemy import text

from app.core.config import get_settings
from app.core.response import ok
from app.models.base import engine

router = APIRouter(prefix="/api", tags=["健康检查"])


async def _check_database() -> str:
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return "ok"
    except Exception:
        return "error"


def _check_milvus_sync(host: str, port: int) -> str:
    """pymilvus 为同步客户端，放到线程池执行"""
    try:
        connections.connect(alias="health_check", host=host, port=port, timeout=3)
        connections.disconnect("health_check")
        return "ok"
    except Exception:
        return "error"


async def _check_mineru(base_url: str) -> str:
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            resp = await client.get(f"{base_url.rstrip('/')}/health")
        return "ok" if resp.status_code == 200 else "error"
    except Exception:
        return "error"


@router.get("/health")
async def health() -> dict:
    """健康检查：报告各依赖连通性，不因单个依赖不可用而返回失败"""
    settings = get_settings()
    database, milvus, mineru = await asyncio.gather(
        _check_database(),
        asyncio.to_thread(_check_milvus_sync, settings.milvus_host, settings.milvus_port),
        _check_mineru(settings.mineru_api_url),
    )
    return ok({"status": "ok", "database": database, "milvus": milvus, "mineru": mineru})

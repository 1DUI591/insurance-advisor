"""FastAPI 依赖注入"""

from collections.abc import AsyncIterator

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import BizException, ErrorCode
from app.core.security import decode_access_token
from app.models.base import async_session_factory
from app.models.user import User

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_db_session() -> AsyncIterator[AsyncSession]:
    """请求级数据库会话"""
    async with async_session_factory() as session:
        yield session


def get_app_settings() -> Settings:
    return get_settings()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    session: AsyncSession = Depends(get_db_session),
) -> User:
    """解析 Bearer Token 并返回当前用户"""
    if credentials is None:
        raise BizException(ErrorCode.UNAUTHORIZED, "请先登录", status_code=401)

    payload = decode_access_token(credentials.credentials)
    if not payload or not payload.get("sub"):
        raise BizException(ErrorCode.UNAUTHORIZED, "登录已过期，请重新登录", status_code=401)

    user = await session.get(User, int(payload["sub"]))
    if user is None:
        raise BizException(ErrorCode.UNAUTHORIZED, "登录已过期，请重新登录", status_code=401)
    return user

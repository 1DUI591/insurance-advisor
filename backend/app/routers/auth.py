"""注册 / 登录 / 当前用户路由"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_db_session
from app.core.response import ok
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, UserOut
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/register")
async def register(
    payload: RegisterRequest, session: AsyncSession = Depends(get_db_session)
) -> dict:
    service = AuthService(session)
    result = await service.register(payload.username, payload.password)
    return ok(result.model_dump(mode="json"))


@router.post("/login")
async def login(
    payload: LoginRequest, session: AsyncSession = Depends(get_db_session)
) -> dict:
    service = AuthService(session)
    result = await service.login(payload.username, payload.password)
    return ok(result.model_dump(mode="json"))


@router.get("/me")
async def me(user: User = Depends(get_current_user)) -> dict:
    return ok(UserOut.model_validate(user).model_dump(mode="json"))

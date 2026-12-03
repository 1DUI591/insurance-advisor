"""会话管理路由（按用户隔离）"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_db_session
from app.core.response import ok
from app.models.user import User
from app.schemas.chat import MessageOut, SessionCreateRequest, SessionOut
from app.services.session_service import SessionService

router = APIRouter(prefix="/api/sessions", tags=["会话管理"])


@router.post("")
async def create_session(
    payload: SessionCreateRequest | None = None,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = SessionService(session)
    chat_session = await service.create_session(
        user.id, payload.title if payload else "新会话"
    )
    return ok(SessionOut.model_validate(chat_session).model_dump(mode="json"))


@router.get("")
async def list_sessions(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = SessionService(session)
    sessions = await service.list_sessions(user.id)
    return ok([SessionOut.model_validate(item).model_dump(mode="json") for item in sessions])


@router.get("/{session_id}/messages")
async def list_messages(
    session_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = SessionService(session)
    messages = await service.list_messages(session_id, user.id)
    return ok([MessageOut.model_validate(item).model_dump(mode="json") for item in messages])

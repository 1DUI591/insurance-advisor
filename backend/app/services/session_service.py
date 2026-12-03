"""会话业务逻辑"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BizException, ErrorCode
from app.models.chat_session import ChatSession
from app.models.message import Message
from app.repositories.message_repo import MessageRepository
from app.repositories.session_repo import SessionRepository


class SessionService:
    def __init__(self, session: AsyncSession):
        self.session_repo = SessionRepository(session)
        self.message_repo = MessageRepository(session)

    async def create_session(self, user_id: int, title: str = "新会话") -> ChatSession:
        return await self.session_repo.create(user_id, title=title or "新会话")

    async def list_sessions(self, user_id: int) -> list[ChatSession]:
        return await self.session_repo.list_all(user_id)

    async def list_messages(self, session_id: int, user_id: int) -> list[Message]:
        chat_session = await self.session_repo.get(session_id)
        if chat_session is None or chat_session.user_id != user_id:
            # 不区分“不存在”与“无权访问”，避免泄露他人会话
            raise BizException(ErrorCode.NOT_FOUND, "会话不存在", status_code=404)
        return await self.message_repo.list_by_session(session_id)

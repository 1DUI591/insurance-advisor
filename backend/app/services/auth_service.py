"""认证业务逻辑：注册、登录、历史数据归属"""

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BizException, ErrorCode
from app.core.security import create_access_token, hash_password, verify_password
from app.models.chat_session import ChatSession
from app.models.order import Order
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import TokenResponse, UserOut


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.users = UserRepository(session)

    async def register(self, username: str, password: str) -> TokenResponse:
        username = username.strip()
        if await self.users.get_by_username(username):
            raise BizException(ErrorCode.USERNAME_TAKEN, "用户名已存在")

        is_first_user = await self.users.count() == 0
        user = await self.users.create(username, hash_password(password))

        if is_first_user:
            # 首个注册用户接管登录体系上线前的历史会话与订单
            await self.session.execute(
                update(ChatSession)
                .where(ChatSession.user_id.is_(None))
                .values(user_id=user.id)
            )
            await self.session.execute(
                update(Order).where(Order.user_id.is_(None)).values(user_id=user.id)
            )
            await self.session.commit()

        return self._token_response(user)

    async def login(self, username: str, password: str) -> TokenResponse:
        user = await self.users.get_by_username(username.strip())
        if user is None or not verify_password(password, user.password_hash):
            raise BizException(ErrorCode.UNAUTHORIZED, "用户名或密码错误", status_code=401)
        return self._token_response(user)

    async def get_user(self, user_id: int) -> User:
        user = await self.users.get(user_id)
        if user is None:
            raise BizException(ErrorCode.UNAUTHORIZED, "登录已过期，请重新登录", status_code=401)
        return user

    @staticmethod
    def _token_response(user: User) -> TokenResponse:
        return TokenResponse(
            access_token=create_access_token(user.id, user.username),
            user=UserOut.model_validate(user),
        )

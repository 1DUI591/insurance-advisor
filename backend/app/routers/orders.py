"""投保订单路由（按用户隔离）"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_db_session
from app.core.response import ok
from app.models.user import User
from app.schemas.order import OrderCreateRequest, OrderOut
from app.services.order_service import OrderService

router = APIRouter(prefix="/api/orders", tags=["投保订单"])


@router.post("")
async def create_order(
    payload: OrderCreateRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = OrderService(session)
    order = await service.create_order(payload, user.id)
    return ok(OrderOut.model_validate(order).model_dump(mode="json"))


@router.get("")
async def list_orders(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = OrderService(session)
    orders = await service.list_orders(user.id)
    return ok([OrderOut.model_validate(item).model_dump(mode="json") for item in orders])

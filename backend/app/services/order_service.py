"""投保订单业务逻辑

完整投保流程的演示实现：
- 校验商品与健康告知完整性
- 健康告知存在异常项时标记 needs_review，交由人工核保跟进
- 不输出任何承保 / 核保结论（合规要求）
"""

from __future__ import annotations

import random
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BizException, ErrorCode
from app.models.order import Order
from app.repositories.order_repo import OrderRepository
from app.repositories.product_repo import ProductRepository
from app.schemas.order import OrderCreateRequest


class OrderService:
    def __init__(self, session: AsyncSession):
        self.product_repo = ProductRepository(session)
        self.order_repo = OrderRepository(session)

    async def create_order(self, payload: OrderCreateRequest, user_id: int) -> Order:
        product = await self.product_repo.get(payload.product_id)
        if product is None or not product.is_on_sale:
            raise BizException(ErrorCode.NOT_FOUND, "商品不存在或已下架", status_code=404)

        health_answers = [item.model_dump() for item in payload.health_answers]

        if product.needs_health_declaration:
            expected = list(product.health_questions or [])
            # 只保留商品定义的告知题目的答案
            expected_set = set(expected)
            health_answers = [
                item for item in health_answers if item["question"] in expected_set
            ]
            answered = {item["question"] for item in health_answers}
            missing = [question for question in expected if question not in answered]
            if missing:
                raise BizException(
                    ErrorCode.VALIDATION_ERROR,
                    f"请完成健康告知（缺失 {len(missing)} 项）",
                )
        else:
            health_answers = []

        needs_review = any(item["answer"] == "yes" for item in health_answers)

        order = Order(
            user_id=user_id,
            order_no=self._generate_order_no(),
            product_id=product.id,
            product_name=product.name,
            insurance_type=product.insurance_type,
            customer_name=payload.customer_name,
            phone=payload.phone,
            age=payload.age,
            gender=payload.gender,
            health_answers=health_answers,
            needs_review=needs_review,
            amount=product.price_yearly,
            status="submitted",
        )
        return await self.order_repo.create(order)

    async def list_orders(self, user_id: int) -> list[Order]:
        return await self.order_repo.list_all(user_id)

    @staticmethod
    def _generate_order_no() -> str:
        return f"ADV{datetime.now():%Y%m%d%H%M%S}{random.randint(1000, 9999)}"

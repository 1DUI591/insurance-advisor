"""投保订单模型：完整投保流程的结果记录（演示，不做真实支付与核保结论）"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=True
    )
    order_no: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    # 下单时的商品快照
    product_name: Mapped[str] = mapped_column(String(255))
    insurance_type: Mapped[str] = mapped_column(String(32))

    customer_name: Mapped[str] = mapped_column(String(50))
    phone: Mapped[str] = mapped_column(String(20))
    age: Mapped[int] = mapped_column(Integer)
    gender: Mapped[str] = mapped_column(String(8))

    # 健康告知答案：[{"question": ..., "answer": "yes"|"no"}]
    health_answers: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    # 告知存在异常项，需人工核保跟进（不输出核保结论）
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)

    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    status: Mapped[str] = mapped_column(String(32), default="submitted")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

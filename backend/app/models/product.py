"""商品模型：保险商城展示与投保"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    insurance_type: Mapped[str] = mapped_column(String(32), index=True)
    name: Mapped[str] = mapped_column(String(255))
    clause_no: Mapped[str] = mapped_column(String(64), default="")
    clause_version: Mapped[str] = mapped_column(String(64), default="")
    slogan: Mapped[str] = mapped_column(String(255), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    # 保障责任：[{"name": ..., "description": ...}]
    coverage_items: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    # 健康告知题目（投保时逐题回答）
    health_questions: Mapped[list[str]] = mapped_column(JSON, default=list)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    # 年缴保费起价（按 10 万保额、最低费率示例计算）
    price_yearly: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    needs_health_declaration: Mapped[bool] = mapped_column(Boolean, default=True)
    is_on_sale: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

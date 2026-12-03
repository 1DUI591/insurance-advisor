"""保费费率表：供保费测算工具查询"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class PremiumRate(Base):
    __tablename__ = "premium_rates"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    insurance_type: Mapped[str] = mapped_column(String(32), index=True)
    product_name: Mapped[str] = mapped_column(String(255))
    gender: Mapped[str] = mapped_column(String(8), default="any")  # male / female / any
    min_age: Mapped[int] = mapped_column(Integer)
    max_age: Mapped[int] = mapped_column(Integer)
    payment_years: Mapped[int] = mapped_column(Integer)
    # 每千元保额年保费
    rate_per_thousand: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

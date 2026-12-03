"""保费测算工具：按演示费率表计算年保费"""

from __future__ import annotations

from decimal import Decimal

from langchain_core.tools import tool

from app.models.base import async_session_factory
from app.repositories.rate_repo import RateRepository


@tool
async def calculate_premium(
    insurance_type: str,
    gender: str,
    age: int,
    coverage_amount: int,
    payment_years: int,
) -> dict:
    """按险种、性别、年龄、保额（元）、缴费年限查询演示费率并计算年保费。"""
    async with async_session_factory() as session:
        rate = await RateRepository(session).find_rate(
            insurance_type=insurance_type,
            gender=gender,
            age=age,
            payment_years=payment_years,
        )

    if rate is None:
        return {"success": False, "message": "未找到匹配的演示费率，无法测算"}

    annual_premium = (
        rate.rate_per_thousand * Decimal(coverage_amount) / Decimal(1000)
    ).quantize(Decimal("0.01"))

    return {
        "success": True,
        "product_name": rate.product_name,
        "annual_premium": float(annual_premium),
        "rate_per_thousand": float(rate.rate_per_thousand),
        "note": "演示费率，实际保费以保险公司报价为准",
    }

"""保费费率数据访问"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.premium_rate import PremiumRate


class RateRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_rate(
        self, insurance_type: str, gender: str, age: int, payment_years: int
    ) -> PremiumRate | None:
        """按险种/性别/年龄区间/缴费期查费率；同条件优先精确性别，其次 any"""
        result = await self.session.execute(
            select(PremiumRate)
            .where(
                PremiumRate.insurance_type == insurance_type,
                PremiumRate.gender.in_([gender, "any"]),
                PremiumRate.min_age <= age,
                PremiumRate.max_age >= age,
                PremiumRate.payment_years == payment_years,
            )
            .order_by((PremiumRate.gender == gender).desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

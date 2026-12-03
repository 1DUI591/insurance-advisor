"""客户画像槽位数据访问"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer_profile import CustomerProfile


class ProfileRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create(self, profile_key: str = "default") -> CustomerProfile:
        result = await self.session.execute(
            select(CustomerProfile).where(CustomerProfile.profile_key == profile_key)
        )
        profile = result.scalar_one_or_none()
        if profile is None:
            profile = CustomerProfile(profile_key=profile_key, slots={})
            self.session.add(profile)
            await self.session.commit()
            await self.session.refresh(profile)
        return profile

    async def update_slots(self, profile_key: str, slots: dict[str, Any]) -> CustomerProfile:
        profile = await self.get_or_create(profile_key)
        merged = {**(profile.slots or {}), **slots}
        profile.slots = merged
        await self.session.commit()
        await self.session.refresh(profile)
        return profile

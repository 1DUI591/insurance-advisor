"""商品数据访问"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product


class ProductRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_on_sale(self, insurance_type: str | None = None) -> list[Product]:
        statement = select(Product).where(Product.is_on_sale.is_(True))
        if insurance_type:
            statement = statement.where(Product.insurance_type == insurance_type)
        statement = statement.order_by(Product.sort_order.asc(), Product.id.asc())
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def get(self, product_id: int) -> Product | None:
        return await self.session.get(Product, product_id)

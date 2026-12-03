"""商品业务逻辑"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BizException, ErrorCode
from app.models.document_status import InsuranceType
from app.models.product import Product
from app.repositories.product_repo import ProductRepository


class ProductService:
    def __init__(self, session: AsyncSession):
        self.repo = ProductRepository(session)

    async def list_products(self, insurance_type: str | None = None) -> list[Product]:
        if insurance_type and insurance_type not in InsuranceType.ALL:
            raise BizException(ErrorCode.VALIDATION_ERROR, "险种不合法")
        return await self.repo.list_on_sale(insurance_type)

    async def get_product(self, product_id: int) -> Product:
        product = await self.repo.get(product_id)
        if product is None or not product.is_on_sale:
            raise BizException(ErrorCode.NOT_FOUND, "商品不存在或已下架", status_code=404)
        return product

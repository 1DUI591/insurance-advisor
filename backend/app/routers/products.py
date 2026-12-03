"""保险商城商品路由"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db_session
from app.core.response import ok
from app.schemas.product import ProductOut
from app.services.product_service import ProductService

router = APIRouter(prefix="/api/products", tags=["保险商城"])


@router.get("")
async def list_products(
    insurance_type: str | None = None,
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = ProductService(session)
    products = await service.list_products(insurance_type)
    return ok([ProductOut.model_validate(item).model_dump(mode="json") for item in products])


@router.get("/{product_id}")
async def get_product(
    product_id: int, session: AsyncSession = Depends(get_db_session)
) -> dict:
    service = ProductService(session)
    product = await service.get_product(product_id)
    return ok(ProductOut.model_validate(product).model_dump(mode="json"))

from decimal import Decimal

import pytest
from app.core.exceptions import BizException
from app.models.document_status import InsuranceType
from app.services.product_service import ProductService
from app.services.seed_service import build_seed_products
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture()
async def seeded_session(db_session: AsyncSession) -> AsyncSession:
    price_map = {insurance_type: Decimal("500.00") for insurance_type in InsuranceType.ALL}
    db_session.add_all(build_seed_products(price_map))
    await db_session.commit()
    return db_session


async def test_list_products_returns_four(seeded_session):
    service = ProductService(seeded_session)
    products = await service.list_products()

    assert len(products) == 4
    assert {product.insurance_type for product in products} == set(InsuranceType.ALL)
    assert all(product.price_yearly == Decimal("500.00") for product in products)


async def test_filter_products_by_insurance_type(seeded_session):
    service = ProductService(seeded_session)
    products = await service.list_products(InsuranceType.CRITICAL)

    assert len(products) == 1
    assert products[0].name == "安心重疾险"
    assert products[0].health_questions


async def test_invalid_insurance_type_raises(seeded_session):
    service = ProductService(seeded_session)

    with pytest.raises(BizException) as exc_info:
        await service.list_products("unknown")

    assert exc_info.value.code == "VALIDATION_ERROR"


async def test_get_missing_product_returns_404(seeded_session):
    service = ProductService(seeded_session)

    with pytest.raises(BizException) as exc_info:
        await service.get_product(9999)

    assert exc_info.value.status_code == 404
    assert exc_info.value.code == "NOT_FOUND"

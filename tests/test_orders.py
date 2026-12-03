from decimal import Decimal

import pytest
from app.core.exceptions import BizException
from app.models.document_status import InsuranceType
from app.models.product import Product
from app.schemas.order import HealthAnswer, OrderCreateRequest
from app.services.order_service import OrderService
from app.services.seed_service import build_seed_products
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture()
async def seeded_session(db_session: AsyncSession) -> AsyncSession:
    price_map = {insurance_type: Decimal("500.00") for insurance_type in InsuranceType.ALL}
    db_session.add_all(build_seed_products(price_map))
    await db_session.commit()
    return db_session


async def _get_product(session: AsyncSession, insurance_type: str) -> Product:
    result = await session.execute(
        select(Product).where(Product.insurance_type == insurance_type)
    )
    return result.scalar_one()


def _base_payload(product_id: int, **overrides) -> OrderCreateRequest:
    data = {
        "product_id": product_id,
        "customer_name": "张三",
        "phone": "13800138000",
        "age": 30,
        "gender": "male",
        "health_answers": [],
    }
    data.update(overrides)
    return OrderCreateRequest(**data)


async def test_accident_order_without_health_declaration(seeded_session):
    product = await _get_product(seeded_session, InsuranceType.ACCIDENT)
    service = OrderService(seeded_session)

    order = await service.create_order(_base_payload(product.id), user_id=1)

    assert order.order_no.startswith("ADV")
    assert order.product_name == "无忧综合意外险"
    assert order.status == "submitted"
    assert order.needs_review is False
    assert order.health_answers == []
    assert order.amount == Decimal("500.00")


async def test_critical_order_requires_health_answers(seeded_session):
    product = await _get_product(seeded_session, InsuranceType.CRITICAL)
    service = OrderService(seeded_session)

    with pytest.raises(BizException) as exc_info:
        await service.create_order(_base_payload(product.id), user_id=1)

    assert exc_info.value.code == "VALIDATION_ERROR"
    assert "健康告知" in exc_info.value.message


async def test_critical_order_with_all_healthy_answers(seeded_session):
    product = await _get_product(seeded_session, InsuranceType.CRITICAL)
    answers = [HealthAnswer(question=question, answer="no") for question in product.health_questions]
    service = OrderService(seeded_session)

    order = await service.create_order(
        _base_payload(product.id, health_answers=answers), user_id=1
    )

    assert order.needs_review is False
    assert len(order.health_answers) == len(product.health_questions)


async def test_critical_order_with_abnormal_answer_needs_review(seeded_session):
    product = await _get_product(seeded_session, InsuranceType.CRITICAL)
    answers = [
        HealthAnswer(
            question=question,
            answer="yes" if index == 0 else "no",
        )
        for index, question in enumerate(product.health_questions)
    ]
    service = OrderService(seeded_session)

    order = await service.create_order(
        _base_payload(product.id, health_answers=answers), user_id=1
    )

    # 有异常告知时仅标记人工跟进，不给出核保结论
    assert order.needs_review is True
    assert order.status == "submitted"


async def test_missing_product_raises_404(seeded_session):
    service = OrderService(seeded_session)

    with pytest.raises(BizException) as exc_info:
        await service.create_order(_base_payload(9999), user_id=1)

    assert exc_info.value.status_code == 404

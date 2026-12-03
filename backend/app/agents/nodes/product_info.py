"""商品信息节点：不需要查询条款时，直接从商品库加载产品信息"""

from __future__ import annotations

import logging

from app.agents.state import AgentState
from app.models.base import async_session_factory
from app.models.document_status import InsuranceType
from app.repositories.product_repo import ProductRepository

logger = logging.getLogger(__name__)


async def load_product_info_node(state: AgentState) -> dict:
    insurance_type = state.get("insurance_type")
    products: list[dict] = []
    try:
        async with async_session_factory() as session:
            items = await ProductRepository(session).list_on_sale(
                insurance_type if insurance_type in InsuranceType.ALL else None
            )
        products = [
            {
                "name": item.name,
                "insurance_type": item.insurance_type,
                "slogan": item.slogan,
                "price_yearly": float(item.price_yearly),
                "clause_no": item.clause_no,
                "clause_version": item.clause_version,
                "coverage_items": item.coverage_items,
            }
            for item in items
        ]
    except Exception:
        logger.warning("商品信息加载失败", exc_info=True)

    return {"tool_results": {**(state.get("tool_results") or {}), "products": products}}

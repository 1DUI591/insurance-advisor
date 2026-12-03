"""商品相关 Pydantic 模型"""

from pydantic import BaseModel, ConfigDict


class CoverageItem(BaseModel):
    name: str
    description: str


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    insurance_type: str
    name: str
    clause_no: str
    clause_version: str
    slogan: str
    description: str
    coverage_items: list[CoverageItem]
    health_questions: list[str]
    tags: list[str]
    price_yearly: float
    needs_health_declaration: bool
    is_on_sale: bool
    sort_order: int

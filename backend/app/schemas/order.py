"""投保订单相关 Pydantic 模型"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class HealthAnswer(BaseModel):
    question: str = Field(min_length=1)
    answer: Literal["yes", "no"]


class OrderCreateRequest(BaseModel):
    product_id: int
    customer_name: str = Field(min_length=2, max_length=50)
    phone: str = Field(pattern=r"^1[3-9]\d{9}$")
    age: int = Field(ge=18, le=70)
    gender: Literal["male", "female"]
    health_answers: list[HealthAnswer] = Field(default_factory=list)


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_no: str
    product_id: int
    product_name: str
    insurance_type: str
    customer_name: str
    phone: str
    age: int
    gender: str
    health_answers: list[dict[str, Any]]
    needs_review: bool
    amount: float
    status: str
    created_at: datetime

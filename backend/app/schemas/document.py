"""文档相关 Pydantic 模型"""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    file_type: str
    insurance_type: str
    product_name: str
    clause_no: str
    clause_version: str
    effective_date: date | None
    is_active: bool
    status: str
    error_message: str | None
    parent_chunk_count: int
    created_at: datetime

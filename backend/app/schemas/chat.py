"""对话相关 Pydantic 模型"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    session_id: int | None = None
    question: str = Field(min_length=1, max_length=2000)


class SessionCreateRequest(BaseModel):
    title: str = Field(default="新会话", max_length=120)


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime
    updated_at: datetime


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    role: str
    content: str
    sources: list[dict[str, Any]] | None
    compliance_result: dict[str, Any] | None
    created_at: datetime

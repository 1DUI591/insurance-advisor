"""统一 API 响应格式：{ success, data?, error? }"""

from typing import Any

from pydantic import BaseModel


class ErrorInfo(BaseModel):
    code: str
    message: str


class ApiResponse(BaseModel):
    success: bool = True
    data: Any | None = None
    error: ErrorInfo | None = None


def ok(data: Any = None) -> dict[str, Any]:
    """成功响应"""
    return {"success": True, "data": data, "error": None}


def fail(code: str, message: str) -> dict[str, Any]:
    """失败响应"""
    return {"success": False, "data": None, "error": {"code": code, "message": message}}

"""业务异常与全局异常处理器"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.response import fail

logger = logging.getLogger(__name__)


class BizException(Exception):
    """业务异常：由全局处理器统一转换为统一响应格式"""

    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class ErrorCode:
    """业务错误码"""

    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_FOUND = "NOT_FOUND"
    UNAUTHORIZED = "UNAUTHORIZED"
    USERNAME_TAKEN = "USERNAME_TAKEN"
    INVALID_FILE_TYPE = "INVALID_FILE_TYPE"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    PARSE_FAILED = "PARSE_FAILED"
    LLM_ERROR = "LLM_ERROR"
    EMBEDDING_ERROR = "EMBEDDING_ERROR"
    RERANK_ERROR = "RERANK_ERROR"
    VECTOR_STORE_ERROR = "VECTOR_STORE_ERROR"
    COMPLIANCE_BLOCKED = "COMPLIANCE_BLOCKED"
    INTERNAL_ERROR = "INTERNAL_ERROR"


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(BizException)
    async def biz_exception_handler(request: Request, exc: BizException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=fail(exc.code, exc.message),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        codes = {404: ErrorCode.NOT_FOUND, 405: "METHOD_NOT_ALLOWED"}
        code = codes.get(exc.status_code, f"HTTP_{exc.status_code}")
        return JSONResponse(
            status_code=exc.status_code,
            content=fail(code, str(exc.detail)),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        message = "请求参数校验失败"
        errors = exc.errors()
        if errors:
            first = errors[0]
            loc = ".".join(str(item) for item in first.get("loc", []) if item != "body")
            msg = str(first.get("msg", message))
            message = f"{loc}: {msg}" if loc else msg
        return JSONResponse(status_code=422, content=fail(ErrorCode.VALIDATION_ERROR, message))

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("未处理的异常: %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content=fail(ErrorCode.INTERNAL_ERROR, "服务器内部错误，请稍后重试"),
        )

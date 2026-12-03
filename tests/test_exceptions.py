from app.core.exceptions import BizException, register_exception_handlers
from fastapi import FastAPI
from fastapi.testclient import TestClient


def _build_app() -> FastAPI:
    test_app = FastAPI()
    register_exception_handlers(test_app)

    @test_app.get("/boom")
    def boom():
        raise BizException("NOT_FOUND", "资源不存在", status_code=404)

    return test_app


def test_biz_exception_handler():
    client = TestClient(_build_app())
    resp = client.get("/boom")

    assert resp.status_code == 404
    assert resp.json() == {
        "success": False,
        "data": None,
        "error": {"code": "NOT_FOUND", "message": "资源不存在"},
    }

def test_health_returns_unified_response(client):
    resp = client.get("/api/health")

    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["error"] is None
    data = body["data"]
    assert data["status"] == "ok"
    # 依赖未启动时也返回 error 状态，而非接口失败
    assert data["database"] in {"ok", "error"}
    assert data["milvus"] in {"ok", "error"}
    assert data["mineru"] in {"ok", "error"}

def test_unknown_route_returns_unified_error(client):
    resp = client.get("/api/not-exists")

    assert resp.status_code == 404
    body = resp.json()
    assert body["success"] is False
    assert body["data"] is None
    assert body["error"]["code"] == "NOT_FOUND"

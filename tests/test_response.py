from app.core.response import fail, ok


def test_ok_wrapper():
    assert ok({"a": 1}) == {"success": True, "data": {"a": 1}, "error": None}


def test_fail_wrapper():
    assert fail("X", "出错了") == {
        "success": False,
        "data": None,
        "error": {"code": "X", "message": "出错了"},
    }

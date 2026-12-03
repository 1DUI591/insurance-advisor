from app.agents.nodes import static
from app.agents.nodes.static import chitchat_node


async def test_first_and_second_chitchat_return_short_reply():
    result = await chitchat_node({"question": "你好", "chitchat_count": 0})

    assert result["chitchat_count"] == 1
    assert result["candidate_answer"] == static.CHITCHAT_SHORT_REPLY
    assert "保险" in result["candidate_answer"]

    result = await chitchat_node({"chitchat_count": result["chitchat_count"]})
    assert result["chitchat_count"] == 2
    assert result["candidate_answer"] == static.CHITCHAT_SHORT_REPLY


async def test_third_chitchat_returns_fixed_reply():
    result = await chitchat_node({"chitchat_count": 2})

    assert result["chitchat_count"] == 3
    assert result["candidate_answer"] == static.CHITCHAT_LIMIT_REPLY


async def test_chitchat_after_limit_keeps_fixed_reply():
    result = await chitchat_node({"chitchat_count": 3})

    assert result["chitchat_count"] == 4
    assert result["candidate_answer"] == static.CHITCHAT_LIMIT_REPLY

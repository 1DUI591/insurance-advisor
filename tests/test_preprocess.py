from app.agents.intents import Intent
from app.agents.nodes.preprocess import fallback_preprocess, fast_preprocess, preprocess_node


def test_product_info_question_does_not_need_clause():
    result = fallback_preprocess("介绍一下安心重疾险")

    assert result["intent"] == Intent.PRODUCT_ADVICE
    assert result["insurance_type"] == "critical"
    assert result["needs_clause"] is False


def test_clause_question_needs_clause():
    result = fallback_preprocess("安心重疾险的等待期是多久？")

    assert result["intent"] == Intent.CLAUSE_QUERY
    assert result["needs_clause"] is True


def test_underwriting_question_needs_clause():
    result = fallback_preprocess("糖尿病患者投保有什么要求？")

    assert result["intent"] == Intent.UNDERWRITING
    assert result["needs_clause"] is True


def test_compare_searches_all_insurance_types():
    result = fallback_preprocess("寿险和重疾险哪个好？")

    assert result["intent"] == Intent.PRODUCT_COMPARE
    assert result["insurance_type"] is None
    assert result["needs_clause"] is True


def test_fast_path_claims_question():
    result = fast_preprocess("理赔需要哪些材料？")

    assert result is not None
    assert result["intent"] == Intent.CLAIMS
    assert result["needs_clause"] is True


def test_fast_path_product_question():
    result = fast_preprocess("我想买保险")

    assert result is not None
    assert result["intent"] == Intent.PRODUCT_ADVICE
    assert result["needs_clause"] is False


def test_fast_path_chitchat():
    result = fast_preprocess("你好")

    assert result is not None
    assert result["intent"] == Intent.CHITCHAT


def test_fast_path_unknown_question_returns_none():
    assert fast_preprocess("今天天气怎么样？") is None


async def test_preprocess_node_uses_fast_path_without_llm():
    result = await preprocess_node({"question": "理赔需要哪些材料？"})

    assert result["intent"] == Intent.CLAIMS
    assert result["needs_clause"] is True
    assert result["chitchat_count"] == 0

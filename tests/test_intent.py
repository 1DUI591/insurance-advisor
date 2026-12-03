from app.agents.intents import Intent
from app.agents.nodes.intent import keyword_classify


def test_chitchat():
    assert keyword_classify("你好")[0] == Intent.CHITCHAT
    assert keyword_classify("谢谢")[0] == Intent.CHITCHAT


def test_clause_query():
    intent, insurance_type = keyword_classify("重疾险的等待期是多久？")
    assert intent == Intent.CLAUSE_QUERY
    assert insurance_type == "critical"


def test_product_compare():
    assert keyword_classify("A 产品和 B 产品哪个好？")[0] == Intent.PRODUCT_COMPARE


def test_claims():
    assert keyword_classify("理赔需要准备什么材料？")[0] == Intent.CLAIMS


def test_underwriting():
    intent, insurance_type = keyword_classify("他有糖尿病能买吗？")
    assert intent == Intent.UNDERWRITING
    assert insurance_type is None


def test_product_advice_with_insurance_type():
    intent, insurance_type = keyword_classify("30 岁男性买 50 万保额重疾险多少钱？")
    assert intent == Intent.PRODUCT_ADVICE
    assert insurance_type == "critical"


def test_unknown():
    assert keyword_classify("今天天气怎么样？")[0] == Intent.UNKNOWN

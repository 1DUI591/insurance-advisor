from app.agents.nodes.premium import regex_premium_query


def test_parse_premium_query():
    query = regex_premium_query("30 岁男性买 50 万保额重疾险，分 20 年交，保费多少？")

    assert query.is_premium_question is True
    assert query.insurance_type == "critical"
    assert query.gender == "male"
    assert query.age == 30
    assert query.coverage_amount == 500000
    assert query.payment_years == 20


def test_parse_wan_coverage():
    query = regex_premium_query("35 岁女性买 100 万意外险多少钱")

    assert query.insurance_type == "accident"
    assert query.gender == "female"
    assert query.coverage_amount == 1000000


def test_not_premium_question():
    query = regex_premium_query("等待期是多久？")

    assert query.is_premium_question is False

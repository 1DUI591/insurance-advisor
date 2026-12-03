from app.agents.nodes.slots import regex_slots


def test_extract_age_and_family():
    slots = regex_slots("我给我爸买保险，他今年 58 岁，预算 5000 元")

    assert slots["age"] == 58
    assert slots["budget"] == "5000 元"
    assert slots["family_structure"] == "父亲"


def test_extract_spouse():
    slots = regex_slots("我想给我老婆买一份医疗险")

    assert slots["family_structure"] == "配偶"


def test_no_slots():
    assert regex_slots("重疾险的等待期是多久？") == {}

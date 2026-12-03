from app.agents.compliance.rules import (
    detect_banned_phrases,
    has_hard_banned,
    is_conclusion_question,
    sanitize_soft_phrases,
)


def test_detect_hard_banned_phrases():
    hits = detect_banned_phrases("本产品保证收益，稳赚不赔。")

    assert "保证收益" in hits
    assert "稳赚不赔" in hits
    assert has_hard_banned("本产品保证收益，稳赚不赔。") is True


def test_sanitize_soft_phrases():
    sanitized = sanitize_soft_phrases("这是市场上最好的产品，也是绝对唯一的选择。")

    assert detect_banned_phrases(sanitized) == []
    assert "保证收益" not in sanitized


def test_conclusion_question_detection():
    assert is_conclusion_question("他有糖尿病能买吗？") is True
    assert is_conclusion_question("我这种情况能赔吗") is True
    assert is_conclusion_question("能否承保？") is True
    assert is_conclusion_question("重疾险的等待期是多久？") is False
    assert is_conclusion_question("理赔需要准备哪些材料？") is False


def test_clean_answer_has_no_hits():
    assert detect_banned_phrases("根据条款，等待期为 90 日，详见条款编号 AX-CI-2024-002。") == []

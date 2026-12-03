"""合规规则：禁语/绝对化表述检测与越权问题识别（规则层判定，LLM 仅用于改写）"""

from __future__ import annotations

import re

# 硬性禁语：命中则必须阻断或改写（保险销售禁语）
HARD_BANNED_PHRASES = [
    "保证收益",
    "稳赚不赔",
    "稳赚",
    "100%赔付",
    "百分百赔付",
    "零风险",
    "无风险",
    "包赔",
    "一定赔",
    "必然赔",
    "绝对赔付",
    "绝对安全",
]

# 绝对化表述：可自动改写
SOFT_BANNED_PHRASES = ["绝对", "唯一", "最好", "最佳"]

# 越权问题：须由核保/理赔结论决定，禁止模型自行判断
CONCLUSION_PATTERNS = [
    r"能买吗",
    r"可以买吗",
    r"能不能买",
    r"能投保吗",
    r"可以投保吗",
    r"能否承保",
    r"是否可以承保",
    r"能通过核保吗",
    r"会不会拒保",
    r"能赔吗",
    r"可以赔吗",
    r"赔不赔",
    r"能否理赔",
    r"是否可以理赔",
    r"能报销吗",
]

CONCLUSION_TEMPLATE = (
    "关于您关心的能否承保 / 能否理赔问题，需要由保险公司根据您的具体情况作出核保或理赔结论，"
    "我无法替您判断。建议您咨询人工保险顾问，或提交正式的核保 / 理赔申请，最终以保险公司的结论为准。"
)

BLOCKED_TEMPLATE = (
    "该回答涉及保险合规限制，无法直接展示。建议您咨询人工保险顾问获取准确信息。"
)

_SOFT_REPLACEMENTS = {
    "绝对": "",
    "唯一": "其中之一",
    "最好": "较好",
    "最佳": "较好",
}


def detect_banned_phrases(text: str) -> list[str]:
    """返回命中的禁语（含硬性与软性）"""
    hits: list[str] = []
    for phrase in HARD_BANNED_PHRASES + SOFT_BANNED_PHRASES:
        if phrase in text and phrase not in hits:
            hits.append(phrase)
    return hits


def has_hard_banned(text: str) -> bool:
    return any(phrase in text for phrase in HARD_BANNED_PHRASES)


def sanitize_soft_phrases(text: str) -> str:
    """替换绝对化表述（确定性改写，不依赖模型）"""
    sanitized = text
    for phrase, replacement in _SOFT_REPLACEMENTS.items():
        sanitized = sanitized.replace(phrase, replacement)
    sanitized = re.sub(r"[ \t]{2,}", " ", sanitized)
    return sanitized


def is_conclusion_question(question: str) -> bool:
    """是否为须由核保/理赔结论决定的越权问题"""
    return any(re.search(pattern, question) for pattern in CONCLUSION_PATTERNS)

"""意图识别节点：LLM 分类 + 关键词规则兜底"""

from __future__ import annotations

import logging
import re
from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.agents.intents import Intent
from app.agents.prompts import INTENT_PROMPT
from app.agents.state import AgentState
from app.llm.client import get_llm

logger = logging.getLogger(__name__)

_INSURANCE_KEYWORDS: dict[str, list[str]] = {
    "life": ["寿险", "终身寿", "定期寿"],
    "critical": ["重疾", "重大疾病"],
    "medical": ["医疗", "百万医疗", "住院"],
    "accident": ["意外"],
}


class IntentResult(BaseModel):
    intent: Literal[
        "product_advice",
        "clause_query",
        "product_compare",
        "claims",
        "underwriting",
        "chitchat",
        "unknown",
    ]
    insurance_type: Literal["life", "critical", "medical", "accident"] | None = None


def detect_insurance_type(text: str) -> str | None:
    for insurance_type, keywords in _INSURANCE_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return insurance_type
    return None


def keyword_classify(question: str) -> tuple[str, str | None]:
    """无 LLM 时的关键词兜底分类"""
    text = question.strip()
    insurance_type = detect_insurance_type(text)

    if re.fullmatch(r"[你您]好[呀啊]?|hi|hello|嗨|在吗|谢谢|再见|[。！？!?]*", text, re.I):
        return Intent.CHITCHAT, insurance_type
    if any(keyword in text for keyword in ["对比", "比较", "哪个好", "哪个更", "区别", "差异"]):
        return Intent.PRODUCT_COMPARE, insurance_type
    if any(
        keyword in text
        for keyword in ["理赔", "报销", "赔付流程", "申请材料", "怎么赔", "多久赔"]
    ):
        return Intent.CLAIMS, insurance_type
    if any(
        keyword in text
        for keyword in [
            "核保",
            "健康告知",
            "能不能买",
            "能买吗",
            "可以买吗",
            "糖尿病",
            "高血压",
            "既往症",
            "投保条件",
        ]
    ):
        return Intent.UNDERWRITING, insurance_type
    if any(
        keyword in text
        for keyword in ["多少钱", "保费", "价格", "费用", "缴费", "保额", "介绍", "推荐", "产品"]
    ):
        return Intent.PRODUCT_ADVICE, insurance_type
    if any(
        keyword in text
        for keyword in ["条款", "等待期", "犹豫期", "免责", "保障", "保什么", "赔多少"]
    ):
        return Intent.CLAUSE_QUERY, insurance_type
    return Intent.UNKNOWN, insurance_type


async def classify_intent_node(state: AgentState) -> dict:
    question = state["question"]
    try:
        llm = get_llm(temperature=0)
        structured = llm.with_structured_output(IntentResult)
        result = await structured.ainvoke(
            [SystemMessage(content=INTENT_PROMPT), HumanMessage(content=question)]
        )
        # 产品对比可能跨险种，检索全部 Collection
        insurance_type = None if result.intent == "product_compare" else result.insurance_type
        updates: dict = {"intent": result.intent, "insurance_type": insurance_type}
        if result.intent != Intent.CHITCHAT:
            # 非闲聊打断连续闲聊计数
            updates["chitchat_count"] = 0
        return updates
    except Exception:
        logger.warning("意图识别失败，使用关键词规则", exc_info=True)
        intent, insurance_type = keyword_classify(question)
        if intent == Intent.PRODUCT_COMPARE:
            insurance_type = None
        updates: dict = {"intent": intent, "insurance_type": insurance_type}
        if intent != Intent.CHITCHAT:
            updates["chitchat_count"] = 0
        return updates

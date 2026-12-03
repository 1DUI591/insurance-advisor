"""预处理节点：一次 LLM 调用完成意图识别、槽位抽取、查询改写与检索需求判断"""

from __future__ import annotations

import logging
import re
from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.agents.compliance.rules import is_conclusion_question
from app.agents.intents import Intent
from app.agents.nodes.intent import detect_insurance_type, keyword_classify
from app.agents.nodes.slots import regex_slots
from app.agents.prompts import PREPROCESS_PROMPT
from app.agents.state import AgentState
from app.llm.client import get_llm

logger = logging.getLogger(__name__)

_CLAUSE_KEYWORDS = [
    "条款",
    "等待期",
    "犹豫期",
    "免责",
    "责任",
    "保什么",
    "赔多少",
    "保障范围",
    "健康告知",
    "核保",
    "理赔",
    "报销",
    "除外",
    "定义",
]

# 高置信度关键词：命中即跳过预处理 LLM，降低常见问题延迟
_FAST_CHITCHAT = re.compile(r"^[你您]好[呀啊]?[!！。]?$|^hi$|^hello$|^嗨$|^在吗$|^谢谢[啦了]?$|^再见$", re.I)
_FAST_COMPARE = ["对比", "比较", "哪个好", "哪个更", "区别", "差异"]
_FAST_CLAIMS = ["理赔", "报销", "赔付", "申请材料", "需要哪些材料", "多久赔", "怎么赔"]
_FAST_UNDERWRITING = [
    "核保",
    "健康告知",
    "糖尿病",
    "高血压",
    "既往症",
    "投保条件",
    "能不能买",
    "能买吗",
    "可以买吗",
    "拒保",
    "加费",
]
_FAST_CLAUSE = [
    "条款",
    "等待期",
    "犹豫期",
    "免责",
    "责任",
    "保什么",
    "赔多少",
    "保障范围",
    "现金价值",
    "除外",
    "定义",
]
_FAST_PRODUCT = [
    "多少钱",
    "保费",
    "价格",
    "费用",
    "缴费",
    "保额",
    "介绍",
    "推荐",
    "产品",
    "想买",
    "买保险",
    "购买",
    "投保",
]


def fast_preprocess(question: str) -> dict | None:
    """高置信度关键词快路径：命中时跳过预处理 LLM，未命中返回 None"""
    text = question.strip()
    insurance_type = detect_insurance_type(text)

    if _FAST_CHITCHAT.fullmatch(text):
        return {
            "intent": Intent.CHITCHAT,
            "insurance_type": insurance_type,
            "slots": regex_slots(text),
            "search_query": question,
            "needs_clause": False,
        }

    if any(keyword in text for keyword in _FAST_COMPARE):
        return {
            "intent": Intent.PRODUCT_COMPARE,
            "insurance_type": None,
            "slots": regex_slots(text),
            "search_query": question,
            "needs_clause": True,
        }

    if any(keyword in text for keyword in _FAST_CLAIMS):
        return {
            "intent": Intent.CLAIMS,
            "insurance_type": insurance_type,
            "slots": regex_slots(text),
            "search_query": question,
            "needs_clause": True,
        }

    if any(keyword in text for keyword in _FAST_UNDERWRITING):
        return {
            "intent": Intent.UNDERWRITING,
            "insurance_type": insurance_type,
            "slots": regex_slots(text),
            "search_query": question,
            "needs_clause": True,
        }

    if any(keyword in text for keyword in _FAST_CLAUSE):
        return {
            "intent": Intent.CLAUSE_QUERY,
            "insurance_type": insurance_type,
            "slots": regex_slots(text),
            "search_query": question,
            "needs_clause": True,
        }

    if any(keyword in text for keyword in _FAST_PRODUCT):
        return {
            "intent": Intent.PRODUCT_ADVICE,
            "insurance_type": insurance_type,
            "slots": regex_slots(text),
            "search_query": question,
            "needs_clause": False,
        }

    return None


class PreprocessResult(BaseModel):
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
    age: int | None = None
    family_structure: str | None = None
    budget: str | None = None
    owned_policies: list[str] | None = None
    search_query: str | None = None
    needs_clause: bool = True


def fallback_preprocess(question: str) -> dict:
    """无 LLM 时的规则兜底"""
    intent, insurance_type = keyword_classify(question)
    if intent == Intent.PRODUCT_COMPARE:
        insurance_type = None

    clause_intents = {
        Intent.CLAUSE_QUERY,
        Intent.CLAIMS,
        Intent.UNDERWRITING,
        Intent.PRODUCT_COMPARE,
    }
    needs_clause = intent in clause_intents or any(
        keyword in question for keyword in _CLAUSE_KEYWORDS
    )
    return {
        "intent": intent,
        "insurance_type": insurance_type,
        "slots": regex_slots(question),
        "search_query": question,
        "needs_clause": needs_clause,
    }


async def preprocess_node(state: AgentState) -> dict:
    question = state["question"]
    existing_slots = dict(state.get("slots") or {})
    updates: dict = {"early_conclusion": is_conclusion_question(question)}

    fast = fast_preprocess(question)
    if fast is not None:
        # 高置信度常见问法：跳过 LLM，直接进入对应子图
        fast["slots"] = {**existing_slots, **fast["slots"]}
        updates.update(fast)
    else:
        try:
            llm = get_llm(temperature=0, max_tokens=400)
            structured = llm.with_structured_output(PreprocessResult)
            result = await structured.ainvoke(
                [SystemMessage(content=PREPROCESS_PROMPT), HumanMessage(content=question)]
            )
            extracted_slots = {
                key: value
                for key, value in {
                    "age": result.age,
                    "family_structure": result.family_structure,
                    "budget": result.budget,
                    "owned_policies": result.owned_policies,
                }.items()
                if value
            }
            insurance_type = (
                None if result.intent == Intent.PRODUCT_COMPARE else result.insurance_type
            )
            updates.update(
                {
                    "intent": result.intent,
                    "insurance_type": insurance_type,
                    "slots": {**existing_slots, **extracted_slots},
                    "search_query": (result.search_query or question).strip() or question,
                    "needs_clause": result.needs_clause,
                }
            )
        except Exception:
            logger.warning("预处理失败，使用规则兜底", exc_info=True)
            fallback = fallback_preprocess(question)
            fallback["slots"] = {**existing_slots, **fallback["slots"]}
            updates.update(fallback)

    # 非闲聊打断连续闲聊计数
    if updates.get("intent") != Intent.CHITCHAT:
        updates["chitchat_count"] = 0
    return updates

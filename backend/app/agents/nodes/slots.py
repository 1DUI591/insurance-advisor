"""客户画像槽位抽取节点：增量维护 age / family_structure / budget / owned_policies"""

from __future__ import annotations

import logging
import re

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.agents.prompts import SLOT_PROMPT
from app.agents.state import AgentState
from app.llm.client import get_llm

logger = logging.getLogger(__name__)

_FAMILY_MAP = {
    "爸爸": "父亲",
    "爸": "父亲",
    "父亲": "父亲",
    "妈妈": "母亲",
    "妈": "母亲",
    "母亲": "母亲",
    "儿子": "儿子",
    "女儿": "女儿",
    "老婆": "配偶",
    "老公": "配偶",
    "妻子": "配偶",
    "丈夫": "配偶",
    "孩子": "子女",
    "家人": "家人",
}


class SlotExtraction(BaseModel):
    age: int | None = None
    family_structure: str | None = None
    budget: str | None = None
    owned_policies: list[str] | None = None


def regex_slots(question: str) -> dict:
    """无 LLM 时的槽位兜底抽取"""
    slots: dict = {}
    if match := re.search(r"(\d{1,2})\s*岁", question):
        slots["age"] = int(match.group(1))
    if match := re.search(r"预算\s*(\d+(?:\.\d+)?\s*(?:万|元|块钱)?)", question):
        slots["budget"] = match.group(1).strip()
    family_found = sorted({value for key, value in _FAMILY_MAP.items() if key in question})
    if family_found:
        slots["family_structure"] = "、".join(family_found)
    return slots


async def extract_slots_node(state: AgentState) -> dict:
    question = state["question"]
    existing = dict(state.get("slots") or {})
    extracted: dict = {}
    try:
        llm = get_llm(temperature=0)
        structured = llm.with_structured_output(SlotExtraction)
        result = await structured.ainvoke(
            [SystemMessage(content=SLOT_PROMPT), HumanMessage(content=question)]
        )
        extracted = result.model_dump(exclude_none=True)
    except Exception:
        logger.warning("槽位抽取失败，使用正则规则", exc_info=True)
        extracted = regex_slots(question)
    # 已有值优先保留，新抽取的非空值覆盖
    return {"slots": {**existing, **{k: v for k, v in extracted.items() if v}}}

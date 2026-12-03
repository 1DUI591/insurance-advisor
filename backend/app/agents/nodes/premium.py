"""保费测算工具节点：抽取参数 → 查询费率表计算年保费"""

from __future__ import annotations

import logging
import re
from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.agents.nodes.intent import detect_insurance_type
from app.agents.state import AgentState
from app.agents.tools.premium import calculate_premium
from app.llm.client import get_llm

logger = logging.getLogger(__name__)

PREMIUM_EXTRACT_PROMPT = """从用户问题中抽取保费测算参数，只输出 JSON：
- is_premium_question：是否为保费/价格测算类问题（布尔）
- insurance_type：险种，life/critical/medical/accident 之一或 null
- gender：male 或 female 或 null
- age：年龄（整数）或 null
- coverage_amount：保额（单位：元）或 null，例如 50 万 → 500000
- payment_years：缴费年限（整数）或 null，默认 20"""


class PremiumQuery(BaseModel):
    is_premium_question: bool = False
    insurance_type: Literal["life", "critical", "medical", "accident"] | None = None
    gender: Literal["male", "female"] | None = None
    age: int | None = None
    coverage_amount: int | None = None
    payment_years: int | None = None


def regex_premium_query(question: str) -> PremiumQuery:
    """无 LLM 时的参数兜底抽取"""
    insurance_type = detect_insurance_type(question)
    gender: str | None = None
    if "男" in question:
        gender = "male"
    elif "女" in question:
        gender = "female"

    age = int(match.group(1)) if (match := re.search(r"(\d{1,2})\s*岁", question)) else None
    coverage: int | None = None
    if match := re.search(r"(\d+(?:\.\d+)?)\s*万", question):
        coverage = int(float(match.group(1)) * 10000)
    elif match := re.search(r"保额\s*(\d{4,})", question):
        coverage = int(match.group(1))
    payment_years = int(match.group(1)) if (match := re.search(r"(\d{2})\s*年[交缴]", question)) else 20

    is_premium = any(keyword in question for keyword in ["保费", "多少钱", "价格", "测算", "费用"])
    return PremiumQuery(
        is_premium_question=is_premium,
        insurance_type=insurance_type,  # type: ignore[arg-type]
        gender=gender,  # type: ignore[arg-type]
        age=age,
        coverage_amount=coverage,
        payment_years=payment_years,
    )


async def _extract_query(question: str) -> PremiumQuery:
    try:
        llm = get_llm(temperature=0, max_tokens=200)
        structured = llm.with_structured_output(PremiumQuery)
        result = await structured.ainvoke(
            [SystemMessage(content=PREMIUM_EXTRACT_PROMPT), HumanMessage(content=question)]
        )
        if isinstance(result, PremiumQuery):
            return result
    except Exception:
        logger.warning("保费参数抽取失败，使用正则规则", exc_info=True)
    return regex_premium_query(question)


_PREMIUM_KEYWORDS = ("保费", "多少钱", "价格", "测算", "费用", "报价", "费率")


async def premium_tool_node(state: AgentState) -> dict:
    question = state["question"]

    # 非保费类问题跳过 LLM 参数抽取，避免不必要的模型调用
    if not any(keyword in question for keyword in _PREMIUM_KEYWORDS):
        return {
            "tool_results": {
                **(state.get("tool_results") or {}),
                "premium": {"success": False, "message": "非保费测算问题"},
            }
        }

    query = await _extract_query(question)

    if (
        not query.is_premium_question
        or query.age is None
        or query.coverage_amount is None
        or query.insurance_type is None
    ):
        return {
            "tool_results": {
                **(state.get("tool_results") or {}),
                "premium": {"success": False, "message": "保费测算参数不足"},
            }
        }

    try:
        result = await calculate_premium.ainvoke(
            {
                "insurance_type": query.insurance_type,
                "gender": query.gender or "male",
                "age": query.age,
                "coverage_amount": query.coverage_amount,
                "payment_years": query.payment_years or 20,
            }
        )
    except Exception as exc:
        logger.warning("保费测算失败", exc_info=True)
        result = {"success": False, "message": f"保费测算失败: {exc}"}

    return {"tool_results": {**(state.get("tool_results") or {}), "premium": result}}

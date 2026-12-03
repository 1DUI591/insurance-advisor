"""合规校验节点：输出前硬性拦截

- 禁语/绝对化表述：规则层判定，硬禁语要求 LLM 改写或阻断，软性表述确定性替换
- 越权问题（能否承保/能否理赔）：统一替换为固定话术，不输出模型判断
"""

from __future__ import annotations

import logging

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.compliance.rules import (
    BLOCKED_TEMPLATE,
    CONCLUSION_TEMPLATE,
    detect_banned_phrases,
    has_hard_banned,
    is_conclusion_question,
    sanitize_soft_phrases,
)
from app.agents.prompts import COMPLIANCE_REWRITE_PROMPT
from app.agents.state import AgentState
from app.llm.client import get_llm

logger = logging.getLogger(__name__)


async def _llm_rewrite(answer: str) -> str | None:
    try:
        llm = get_llm(temperature=0)
        response = await llm.ainvoke(
            [
                SystemMessage(content=COMPLIANCE_REWRITE_PROMPT),
                HumanMessage(content=answer),
            ]
        )
        text = response.content if isinstance(response.content, str) else str(response.content)
        return text.strip() or None
    except Exception:
        logger.warning("合规改写失败", exc_info=True)
        return None


async def compliance_check_node(state: AgentState) -> dict:
    question = state.get("question", "")
    candidate = state.get("candidate_answer") or ""

    # 1. 越权问题：不输出模型判断，统一固定话术
    if is_conclusion_question(question):
        return {
            "final_answer": CONCLUSION_TEMPLATE,
            # 固定话术并非基于检索资料，清空引用避免误导
            "sources": [],
            "compliance_result": {
                "status": "blocked",
                "hits": [],
                "reason": "underwriting_or_claims_conclusion",
            },
        }

    hits = detect_banned_phrases(candidate)

    # 2. 无命中：直接放行
    if not hits:
        return {
            "final_answer": candidate,
            "compliance_result": {"status": "passed", "hits": [], "reason": ""},
        }

    # 3. 硬性禁语：LLM 改写一次，仍不合规则直接阻断
    if has_hard_banned(candidate):
        rewritten = await _llm_rewrite(candidate)
        if rewritten and not detect_banned_phrases(rewritten):
            return {
                "final_answer": rewritten,
                "compliance_result": {
                    "status": "rewritten",
                    "hits": hits,
                    "reason": "banned_phrases",
                },
            }
        return {
            "final_answer": BLOCKED_TEMPLATE,
            "sources": [],
            "compliance_result": {
                "status": "blocked",
                "hits": hits,
                "reason": "banned_phrases",
            },
        }

    # 4. 绝对化表述：确定性替换，替换后仍不合规则阻断
    sanitized = sanitize_soft_phrases(candidate)
    if detect_banned_phrases(sanitized):
        return {
            "final_answer": BLOCKED_TEMPLATE,
            "sources": [],
            "compliance_result": {
                "status": "blocked",
                "hits": hits,
                "reason": "absolute_phrases",
            },
        }
    return {
        "final_answer": sanitized,
        "compliance_result": {
            "status": "rewritten",
            "hits": hits,
            "reason": "absolute_phrases",
        },
    }

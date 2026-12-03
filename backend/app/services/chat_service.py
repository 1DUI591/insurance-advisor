"""对话服务：执行 Supervisor 图并以 SSE 事件流返回

流式与合规：
- 生成节点以流式方式调用 LLM，服务端按句做规则校验后逐句输出；
- 图执行完成后仍运行完整合规节点，若最终答案与已输出内容不同（改写/阻断），
  通过 replace 事件纠正客户端展示。
"""

from __future__ import annotations

import logging
import re
from collections.abc import AsyncIterator
from typing import Any

from langchain_core.messages import HumanMessage

from app.agents.graph import PROGRESS_NODES, get_compiled_graph
from app.core.config import get_settings
from app.core.exceptions import BizException, ErrorCode
from app.models.base import async_session_factory
from app.repositories.message_repo import MessageRepository
from app.repositories.profile_repo import ProfileRepository
from app.repositories.session_repo import SessionRepository
from app.services.streaming_compliance import StreamingComplianceFilter

logger = logging.getLogger(__name__)


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", "", text)


def _is_timeout(exc: BaseException) -> bool:
    """沿异常链判断是否为超时错误"""
    current: BaseException | None = exc
    while current is not None:
        if isinstance(current, TimeoutError) or "Timeout" in type(current).__name__:
            return True
        current = current.__cause__ or current.__context__
    return False


def _chunk_content(chunk: Any) -> str:
    if chunk is None:
        return ""
    content = getattr(chunk, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            str(item.get("text", "")) if isinstance(item, dict) else str(item)
            for item in content
        )
    return str(content)


async def stream_chat(
    user_id: int, session_id: int | None, question: str
) -> AsyncIterator[dict[str, Any]]:
    async with async_session_factory() as session:
        session_repo = SessionRepository(session)
        if session_id is None:
            chat_session = await session_repo.create(
                user_id, title=question[:20] or "新会话"
            )
        else:
            chat_session = await session_repo.get(session_id)
            if chat_session is None or chat_session.user_id != user_id:
                raise BizException(ErrorCode.NOT_FOUND, "会话不存在", status_code=404)
        actual_session_id = chat_session.id
        await MessageRepository(session).create(actual_session_id, "user", question)
        profile_key = f"user:{user_id}"
        profile = await ProfileRepository(session).get_or_create(profile_key)
        initial_slots = dict(profile.slots or {})

    yield {"type": "session", "session_id": actual_session_id}

    if not get_settings().llm_api_key:
        yield {
            "type": "error",
            "message": "未配置对话模型 API Key（LLM_API_KEY），请在 .env 中填写后重启服务",
        }
        return

    graph = get_compiled_graph()
    config = {
        "configurable": {"thread_id": f"session-{actual_session_id}"},
        "recursion_limit": 50,
    }
    inputs = {
        "messages": [HumanMessage(content=question)],
        "question": question,
        "session_id": actual_session_id,
        "slots": initial_slots,
        # 每轮显式重置派生字段：Checkpointer 会跨轮保留 state，
        # 若不清空，上一轮的 sources / final_answer 会污染本轮展示。
        "sources": [],
        "retrieved_docs": [],
        "tool_results": {},
        "candidate_answer": "",
        "final_answer": "",
        "compliance_result": {},
    }

    sanitizer = StreamingComplianceFilter()
    streamed_parts: list[str] = []

    try:
        async for event in graph.astream_events(inputs, config=config, version="v2"):
            event_type = event.get("event")
            if event_type == "on_chain_start" and event.get("name") in PROGRESS_NODES:
                yield {"type": "node", "name": event["name"]}
            elif event_type == "on_chat_model_stream":
                metadata = event.get("metadata") or {}
                # 只转发业务生成节点的输出，过滤意图/槽位/改写/合规改写等模型调用
                if metadata.get("langgraph_node") != "generate":
                    continue
                text = _chunk_content((event.get("data") or {}).get("chunk"))
                if not text:
                    continue
                safe_text = sanitizer.feed(text)
                if safe_text:
                    streamed_parts.append(safe_text)
                    yield {"type": "token", "content": safe_text}
        snapshot = await graph.aget_state(config)
        values = snapshot.values or {}
    except Exception as exc:
        logger.exception("对话处理失败")
        message = "回答生成超时，请重试" if _is_timeout(exc) else "对话服务暂时不可用，请稍后重试"
        yield {"type": "error", "message": message}
        return

    tail = sanitizer.flush()
    if tail:
        streamed_parts.append(tail)
        yield {"type": "token", "content": tail}

    answer = values.get("final_answer") or values.get("candidate_answer") or ""
    streamed = "".join(streamed_parts)
    # 忽略空白差异（流式按句做了空白归一化），仅在内容实质不同时纠正
    if answer and _normalize_text(answer) != _normalize_text(streamed):
        yield {"type": "replace", "content": answer}

    sources = values.get("sources") or []
    compliance_result = values.get("compliance_result") or {}
    slots = values.get("slots") or {}

    async with async_session_factory() as session:
        message = await MessageRepository(session).create(
            actual_session_id,
            "assistant",
            answer,
            sources or None,
            compliance_result or None,
        )
        await ProfileRepository(session).update_slots(profile_key, slots)
        await SessionRepository(session).touch(actual_session_id)

    if sources:
        yield {"type": "sources", "items": sources}
    yield {
        "type": "done",
        "message_id": message.id,
        "session_id": actual_session_id,
        "compliance": compliance_result,
    }

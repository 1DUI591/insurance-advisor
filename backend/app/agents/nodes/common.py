"""共享节点：query 改写、混合检索、重排、相关性判断、父块还原、生成"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections.abc import Awaitable, Callable
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from app.agents.intents import Intent
from app.agents.prompts import REWRITE_PROMPT
from app.agents.state import AgentState
from app.core.config import get_settings
from app.llm.client import get_llm
from app.models.base import async_session_factory
from app.models.document_status import InsuranceType
from app.rag.embedding import EmbeddingClient
from app.rag.reranker import Reranker
from app.rag.store import VectorStore
from app.repositories.parent_chunk_repo import ParentChunkRepository

logger = logging.getLogger(__name__)

FALLBACK_MESSAGE = (
    "抱歉，资料库中未查询到相关资料，暂时无法回答这个问题。"
    "您可以补充产品名称或更具体的问题描述。"
)


def resolve_insurance_types(insurance_type: str | None) -> list[str]:
    """险种明确时只检索对应 Collection，否则检索全部险种"""
    if insurance_type in InsuranceType.ALL:
        return [insurance_type]
    return list(InsuranceType.ALL)


async def rewrite_query_node(state: AgentState) -> dict[str, Any]:
    question = state["question"]
    slots = state.get("slots") or {}
    try:
        llm = get_llm(temperature=0)
        response = await llm.ainvoke(
            [
                SystemMessage(content=REWRITE_PROMPT),
                HumanMessage(content=f"客户画像：{slots}\n用户问题：{question}"),
            ]
        )
        query = (response.content or "").strip()
        return {"search_query": query or question}
    except Exception:
        logger.warning("query 改写失败，使用原问题", exc_info=True)
        return {"search_query": question}


async def hybrid_retrieve_node(state: AgentState) -> dict[str, Any]:
    query = state.get("search_query") or state["question"]
    settings = get_settings()
    try:
        dense_vector = await EmbeddingClient(settings).embed_query(query)
        docs = await asyncio.to_thread(
            VectorStore().hybrid_search,
            resolve_insurance_types(state.get("insurance_type")),
            dense_vector,
            query,
            settings.retriever_top_k,
            True,
        )
    except Exception:
        logger.warning("混合检索失败", exc_info=True)
        docs = []
    return {"retrieved_docs": docs}


async def rerank_node(state: AgentState) -> dict[str, Any]:
    docs = state.get("retrieved_docs") or []
    if not docs:
        return {"rerank_applied": False}

    settings = get_settings()
    try:
        results = await Reranker(settings).rerank(
            state["question"],
            [doc.get("content", "") for doc in docs],
            settings.rerank_top_n,
        )
        reordered = [
            {**docs[item["index"]], "rerank_score": item["score"]}
            for item in results
            if 0 <= item["index"] < len(docs)
        ]
        if reordered:
            return {"retrieved_docs": reordered, "rerank_applied": True}
    except Exception:
        logger.warning("重排失败，保留 RRF 融合顺序", exc_info=True)
    return {"rerank_applied": False}


def judge_relevance_node(state: AgentState) -> dict[str, Any]:
    """重排成功时按阈值判断相关性；重排不可用时信任 RRF 召回结果"""
    docs = state.get("retrieved_docs") or []
    if not docs:
        return {"relevance_ok": False}
    # 产品对比类问题表述宽泛，有召回即继续（重排仍用于排序）
    if state.get("intent") == Intent.PRODUCT_COMPARE:
        return {"relevance_ok": True}
    if state.get("rerank_applied"):
        threshold = get_settings().relevance_threshold
        top_score = docs[0].get("rerank_score", 0.0)
        return {"relevance_ok": top_score >= threshold}
    return {"relevance_ok": True}


def route_after_relevance(state: AgentState) -> str:
    return "expand" if state.get("relevance_ok") else "fallback"


async def fallback_node(state: AgentState) -> dict[str, Any]:
    """检索不到相关资料时明确降级，严禁编造"""
    return {"candidate_answer": FALLBACK_MESSAGE, "sources": [], "retrieved_docs": []}


async def expand_parent_node(state: AgentState) -> dict[str, Any]:
    """命中子块后按 parent_chunk_id 取回 PG 父块，还原完整上下文"""
    docs = state.get("retrieved_docs") or []
    if not docs:
        return {"sources": []}

    parent_ids = sorted(
        {doc["parent_chunk_id"] for doc in docs if doc.get("parent_chunk_id")}
    )
    parents: dict = {}
    try:
        async with async_session_factory() as session:
            parents = await ParentChunkRepository(session).get_by_ids(parent_ids)
    except Exception:
        logger.warning("父块读取失败，使用子块内容", exc_info=True)

    expanded: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []
    seen: set[int] = set()
    for doc in docs:
        parent_id = doc.get("parent_chunk_id")
        if parent_id in seen:
            continue
        seen.add(parent_id)
        parent = parents.get(parent_id) if parent_id else None
        content = parent.content if parent else doc.get("content", "")
        heading = parent.heading if parent else ""

        # 引用预览：去掉 Markdown 标题标记与重复的标题行
        preview = re.sub(r"^#{1,6}\s*", "", content.lstrip())
        if heading and preview.startswith(heading):
            preview = preview[len(heading) :].lstrip()

        expanded.append({**doc, "content": content, "heading": heading})
        sources.append(
            {
                "document_id": doc.get("document_id"),
                "parent_chunk_id": parent_id,
                "product_name": doc.get("product_name", ""),
                "clause_no": doc.get("clause_no", ""),
                "clause_version": doc.get("clause_version", ""),
                "effective_date": doc.get("effective_date", ""),
                "heading": heading,
                "content": preview[:300],
            }
        )
    return {"retrieved_docs": expanded, "sources": sources}


_MAX_DOC_CHARS = 1000


def format_context(docs: list[dict[str, Any]]) -> str:
    blocks: list[str] = []
    for doc in docs:
        content = doc.get("content", "")
        if len(content) > _MAX_DOC_CHARS:
            content = content[:_MAX_DOC_CHARS] + "…"
        blocks.append(
            f"【{doc.get('product_name') or '未知产品'} | 条款编号 {doc.get('clause_no') or '未知'}"
            f" | 版本 {doc.get('clause_version') or '未知'}】\n{content}"
        )
    return "\n\n---\n\n".join(blocks)


def format_products_context(products: list[dict[str, Any]]) -> str:
    blocks: list[str] = []
    for product in products:
        coverage = "；".join(
            f"{item.get('name', '')}：{item.get('description', '')}"
            for item in product.get("coverage_items") or []
        )
        blocks.append(
            f"【{product.get('name')}｜{product.get('clause_no', '')} "
            f"{product.get('clause_version', '')}】\n"
            f"{product.get('slogan', '')}\n"
            f"保障责任：{coverage}\n"
            f"年缴保费起价：¥{product.get('price_yearly')}/年（10 万保额示例）"
        )
    return "\n\n---\n\n".join(blocks)


def build_generate_node(
    system_prompt: str,
    tools_provider: Callable[[], Awaitable[list]] | None = None,
    info_system_prompt: str | None = None,
):
    """生成节点工厂：按子图注入系统提示词；无条款资料时可使用商品信息提示词"""

    async def generate_node(state: AgentState) -> dict[str, Any]:
        docs = state.get("retrieved_docs") or []
        tool_results = state.get("tool_results") or {}
        products = tool_results.get("products") or []
        premium_ok = bool((tool_results.get("premium") or {}).get("success"))
        if not docs and not premium_ok and not products:
            return {"candidate_answer": FALLBACK_MESSAGE, "sources": []}

        if docs:
            prompt = system_prompt
            context = format_context(docs)
        elif info_system_prompt and products:
            # 仅产品信息咨询：不引用条款，不附带条款来源
            prompt = info_system_prompt
            context = format_products_context(products)
        else:
            prompt = system_prompt
            context = "（无条款资料）"

        system = (
            f"{prompt}\n\n【客户画像】{state.get('slots') or {}}\n\n"
            f"【工具结果】{tool_results}\n\n【参考资料】\n{context}"
        )
        messages = [SystemMessage(content=system), *(state.get("messages") or [])[-8:]]

        # 限制输出长度，缩短生成耗时
        llm = get_llm(streaming=True, max_tokens=600)
        tools: list = []
        if tools_provider is not None:
            try:
                tools = await tools_provider()
            except Exception:
                logger.warning("外部工具加载失败", exc_info=True)
        answer = await _invoke_llm(llm, messages, tools)
        if not docs:
            # 本轮未附条款资料（纯产品信息/保费测算）：显式清空引用，
            # 否则 Checkpointer 会沿用上一轮 sources，界面出现与本问无关的条款卡片。
            return {"candidate_answer": answer, "sources": [], "retrieved_docs": []}
        return {"candidate_answer": answer}

    return generate_node


_FIRST_TOKEN_TIMEOUT = 8.0
_STREAM_IDLE_TIMEOUT = 15.0
_GENERATION_DEADLINE = 25.0


async def _invoke_llm_streaming(llm, messages: list) -> str:
    """流式生成 + 看门狗：首 token 8 秒超时重试一次；空闲 15 秒或总时长 25 秒超时即失败"""
    for attempt in range(2):
        stream = llm.astream(messages)
        parts: list[str] = []
        first = True
        attempt_started = time.monotonic()
        try:
            while True:
                elapsed = time.monotonic() - attempt_started
                if elapsed > _GENERATION_DEADLINE:
                    raise TimeoutError("回答生成超时")
                try:
                    chunk = await asyncio.wait_for(
                        stream.__anext__(),
                        timeout=min(
                            _FIRST_TOKEN_TIMEOUT if first else _STREAM_IDLE_TIMEOUT,
                            _GENERATION_DEADLINE - elapsed,
                        ),
                    )
                except StopAsyncIteration:
                    return "".join(parts)
                except TimeoutError:
                    if first and attempt == 0:
                        logger.warning("生成首 token 超时，重试一次")
                        break
                    raise
                first = False
                text = _to_text(chunk.content)
                if text:
                    parts.append(text)
        finally:
            aclose = getattr(stream, "aclose", None)
            if aclose is not None:
                await aclose()
    return ""


async def _invoke_llm(llm, messages: list, tools: list) -> str:
    if not tools:
        return await _invoke_llm_streaming(llm, messages)

    try:
        llm_with_tools = llm.bind_tools(tools)
        response = await llm_with_tools.ainvoke(messages)
        tool_calls = getattr(response, "tool_calls", None) or []
        if tool_calls:
            tool_messages: list[ToolMessage] = []
            for call in tool_calls:
                matched = next(
                    (tool for tool in tools if getattr(tool, "name", "") == call.get("name")),
                    None,
                )
                if matched is None:
                    continue
                try:
                    result = await matched.ainvoke(call.get("args") or {})
                except Exception as exc:  # 工具失败不应中断回答
                    result = f"工具调用失败: {exc}"
                tool_messages.append(
                    ToolMessage(content=str(result), tool_call_id=call.get("id", ""))
                )
            if tool_messages:
                response = await llm_with_tools.ainvoke([*messages, response, *tool_messages])
        return _to_text(response.content)
    except Exception:
        logger.warning("MCP 工具调用失败，退回普通生成", exc_info=True)
        response = await llm.ainvoke(messages)
        return _to_text(response.content)


def _to_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            str(item.get("text", "")) if isinstance(item, dict) else str(item)
            for item in content
        )
    return str(content)

"""Agent 共享状态定义（Supervisor 主图与各子图共用）"""

from typing import Annotated, Any, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict, total=False):
    # 会话消息（配合 Checkpointer 持久化为长期记忆）
    messages: Annotated[list[BaseMessage], add_messages]

    # 当前输入
    question: str
    session_id: int

    # 意图与险种
    intent: str
    insurance_type: str | None

    # 连续闲聊计数（非闲聊意图时清零）
    chitchat_count: int

    # 改写后的检索 query
    search_query: str

    # 是否需要查询条款原文（由预处理阶段的 LLM 判断）
    needs_clause: bool

    # 结论类问题（能否承保/理赔）提前短路，直接走合规固定话术
    early_conclusion: bool

    # 客户画像槽位：age / family_structure / budget / owned_policies
    slots: dict[str, Any]

    # 检索与重排
    retrieved_docs: list[dict[str, Any]]
    rerank_applied: bool
    relevance_ok: bool

    # 工具结果（保费测算 / MCP）
    tool_results: dict[str, Any]

    # 合规
    candidate_answer: str
    compliance_result: dict[str, Any]
    final_answer: str

    # 引用来源
    sources: list[dict[str, Any]]

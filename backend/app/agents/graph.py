"""Supervisor 主图：预处理 → 意图路由 → 业务子图 → 合规校验 → 汇总输出"""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from app.agents.checkpointer import get_checkpointer
from app.agents.intents import Intent
from app.agents.nodes.compliance import compliance_check_node
from app.agents.nodes.preprocess import preprocess_node
from app.agents.nodes.static import chitchat_node, unknown_node
from app.agents.nodes.summary import summary_node
from app.agents.prompts import (
    CLAIMS_SYSTEM,
    POLICY_QA_SYSTEM,
    PRODUCT_COMPARE_SYSTEM,
    UNDERWRITING_SYSTEM,
)
from app.agents.state import AgentState
from app.agents.subgraphs.product_advisor import build_product_subgraph
from app.agents.subgraphs.retrieval_base import build_retrieval_subgraph

_compiled_graph = None

# 会向 SSE 推送进度的节点名
PROGRESS_NODES = {
    "preprocess",
    Intent.PRODUCT_ADVICE,
    Intent.CLAUSE_QUERY,
    Intent.PRODUCT_COMPARE,
    Intent.CLAIMS,
    Intent.UNDERWRITING,
    Intent.CHITCHAT,
    Intent.UNKNOWN,
    "compliance",
    "summary",
}


def build_supervisor_graph(checkpointer=None):
    workflow = StateGraph(AgentState)

    workflow.add_node("preprocess", preprocess_node)
    workflow.add_node(Intent.CHITCHAT, chitchat_node)
    workflow.add_node(Intent.UNKNOWN, unknown_node)

    # 五个业务子图（嵌套隔离各业务域）
    workflow.add_node(Intent.CLAUSE_QUERY, build_retrieval_subgraph(POLICY_QA_SYSTEM))
    workflow.add_node(Intent.CLAIMS, build_retrieval_subgraph(CLAIMS_SYSTEM))
    workflow.add_node(Intent.UNDERWRITING, build_retrieval_subgraph(UNDERWRITING_SYSTEM))
    workflow.add_node(
        Intent.PRODUCT_COMPARE, build_retrieval_subgraph(PRODUCT_COMPARE_SYSTEM)
    )
    workflow.add_node(Intent.PRODUCT_ADVICE, build_product_subgraph())

    workflow.add_node("compliance", compliance_check_node)
    workflow.add_node("summary", summary_node)

    workflow.set_entry_point("preprocess")

    route_map = {
        Intent.CHITCHAT: Intent.CHITCHAT,
        Intent.UNKNOWN: Intent.UNKNOWN,
        Intent.PRODUCT_ADVICE: Intent.PRODUCT_ADVICE,
        Intent.CLAUSE_QUERY: Intent.CLAUSE_QUERY,
        Intent.PRODUCT_COMPARE: Intent.PRODUCT_COMPARE,
        Intent.CLAIMS: Intent.CLAIMS,
        Intent.UNDERWRITING: Intent.UNDERWRITING,
        # 结论类问题（能否承保/理赔）提前短路到合规固定话术
        "compliance": "compliance",
    }
    workflow.add_conditional_edges("preprocess", _route_preprocess, route_map)

    # 所有分支输出前统一经过合规校验
    for node in [
        Intent.CHITCHAT,
        Intent.UNKNOWN,
        Intent.PRODUCT_ADVICE,
        Intent.CLAUSE_QUERY,
        Intent.PRODUCT_COMPARE,
        Intent.CLAIMS,
        Intent.UNDERWRITING,
    ]:
        workflow.add_edge(node, "compliance")

    workflow.add_edge("compliance", "summary")
    workflow.add_edge("summary", END)

    return workflow.compile(checkpointer=checkpointer)


def _route_preprocess(state: AgentState) -> str:
    if state.get("early_conclusion"):
        return "compliance"
    intent = state.get("intent") or Intent.UNKNOWN
    return intent if intent in Intent.ALL else Intent.UNKNOWN


def get_compiled_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_supervisor_graph(get_checkpointer())
    return _compiled_graph


def reset_compiled_graph() -> None:
    """测试或 Checkpointer 重建后重置图缓存"""
    global _compiled_graph
    _compiled_graph = None

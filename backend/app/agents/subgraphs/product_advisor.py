"""产品咨询子图：先加载商品信息，按 needs_clause 决定是否检索条款

- 问题涉及条款内容 → 检索条款 + 保费测算 + 生成（引用条款）
- 仅产品信息/价格 → 直接用商品库信息回答，不引用条款
"""

from langgraph.graph import END, StateGraph

from app.agents.nodes.common import (
    build_generate_node,
    expand_parent_node,
    hybrid_retrieve_node,
    judge_relevance_node,
    rerank_node,
    route_after_relevance,
)
from app.agents.nodes.premium import premium_tool_node
from app.agents.nodes.product_info import load_product_info_node
from app.agents.prompts import PRODUCT_ADVICE_SYSTEM, PRODUCT_INFO_SYSTEM
from app.agents.state import AgentState
from app.agents.tools.mcp import load_mcp_tools


def _route_by_needs_clause(state: AgentState) -> str:
    return "retrieve" if state.get("needs_clause") else "premium"


def build_product_subgraph():
    graph = StateGraph(AgentState)
    graph.add_node("load_products", load_product_info_node)
    graph.add_node("retrieve", hybrid_retrieve_node)
    graph.add_node("rerank", rerank_node)
    graph.add_node("relevance", judge_relevance_node)
    graph.add_node("expand", expand_parent_node)
    graph.add_node("premium", premium_tool_node)
    graph.add_node(
        "generate",
        build_generate_node(
            PRODUCT_ADVICE_SYSTEM,
            tools_provider=load_mcp_tools,
            info_system_prompt=PRODUCT_INFO_SYSTEM,
        ),
    )

    graph.set_entry_point("load_products")
    graph.add_conditional_edges(
        "load_products",
        _route_by_needs_clause,
        {"retrieve": "retrieve", "premium": "premium"},
    )
    graph.add_edge("retrieve", "rerank")
    graph.add_edge("rerank", "relevance")
    # 无相关资料时跳过父块还原，仍继续保费测算
    graph.add_conditional_edges(
        "relevance", route_after_relevance, {"expand": "expand", "fallback": "premium"}
    )
    graph.add_edge("expand", "premium")
    graph.add_edge("premium", "generate")
    graph.add_edge("generate", END)
    return graph.compile()

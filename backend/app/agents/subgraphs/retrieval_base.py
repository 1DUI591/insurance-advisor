"""通用检索子图：混合检索 → 重排 → 相关性判断 → 父块还原 → 生成/降级

条款查询、理赔流程、核保规则、产品对比共用此结构，仅系统提示词不同。
查询改写已在主图预处理节点完成（search_query）。
"""

from langgraph.graph import END, StateGraph

from app.agents.nodes.common import (
    build_generate_node,
    expand_parent_node,
    fallback_node,
    hybrid_retrieve_node,
    judge_relevance_node,
    rerank_node,
    route_after_relevance,
)
from app.agents.state import AgentState


def build_retrieval_subgraph(system_prompt: str):
    graph = StateGraph(AgentState)
    graph.add_node("retrieve", hybrid_retrieve_node)
    graph.add_node("rerank", rerank_node)
    graph.add_node("relevance", judge_relevance_node)
    graph.add_node("expand", expand_parent_node)
    graph.add_node("fallback", fallback_node)
    graph.add_node("generate", build_generate_node(system_prompt))

    graph.set_entry_point("retrieve")
    graph.add_edge("retrieve", "rerank")
    graph.add_edge("rerank", "relevance")
    graph.add_conditional_edges(
        "relevance", route_after_relevance, {"expand": "expand", "fallback": "fallback"}
    )
    graph.add_edge("expand", "generate")
    graph.add_edge("generate", END)
    graph.add_edge("fallback", END)
    return graph.compile()

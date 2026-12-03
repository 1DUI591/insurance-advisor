from app.agents.graph import build_supervisor_graph


def test_supervisor_graph_compiles_without_checkpointer():
    graph = build_supervisor_graph(checkpointer=None)

    assert graph is not None
    # 主图节点包含五个业务子图与合规/汇总节点
    node_names = set(graph.get_graph().nodes.keys())
    for expected in (
        "preprocess",
        "product_advice",
        "clause_query",
        "product_compare",
        "claims",
        "underwriting",
        "chitchat",
        "unknown",
        "compliance",
        "summary",
    ):
        assert expected in node_names

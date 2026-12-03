"""咨询意图常量"""


class Intent:
    PRODUCT_ADVICE = "product_advice"  # 产品咨询
    CLAUSE_QUERY = "clause_query"  # 条款查询
    PRODUCT_COMPARE = "product_compare"  # 产品对比
    CLAIMS = "claims"  # 理赔流程
    UNDERWRITING = "underwriting"  # 核保规则
    CHITCHAT = "chitchat"  # 寒暄
    UNKNOWN = "unknown"  # 无法识别

    ALL = (
        PRODUCT_ADVICE,
        CLAUSE_QUERY,
        PRODUCT_COMPARE,
        CLAIMS,
        UNDERWRITING,
        CHITCHAT,
        UNKNOWN,
    )

    LABELS = {
        PRODUCT_ADVICE: "产品咨询",
        CLAUSE_QUERY: "条款查询",
        PRODUCT_COMPARE: "产品对比",
        CLAIMS: "理赔流程",
        UNDERWRITING: "核保规则",
        CHITCHAT: "寒暄",
        UNKNOWN: "无法识别",
    }

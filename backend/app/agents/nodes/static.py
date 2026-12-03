"""寒暄与兜底节点：不检索、不调用子图"""

from app.agents.state import AgentState

# 闲聊回复：简短应答并把用户拉回保险话题
CHITCHAT_SHORT_REPLY = (
    "您好～我是保险顾问助手，可以帮您解读条款、对比产品、测算保费。"
    "您想了解哪方面的保险问题？"
)

# 连续闲聊超过两次后的统一固定回复
CHITCHAT_LIMIT_REPLY = (
    "抱歉，我主要负责保险相关咨询哦～可以问我：条款解读、产品对比、理赔流程、"
    "核保规则或保费测算。请换一个保险问题试试吧。"
)

UNKNOWN_REPLY = (
    "抱歉，我暂时无法理解您的问题。我可以解答保险条款、产品对比、理赔流程、核保规则等问题，"
    "请补充产品名称或更具体的问题描述。"
)


async def chitchat_node(state: AgentState) -> dict:
    """连续闲聊计数：前两次简短引导，超过两次统一固定回复"""
    count = int(state.get("chitchat_count") or 0) + 1
    reply = CHITCHAT_LIMIT_REPLY if count > 2 else CHITCHAT_SHORT_REPLY
    return {"candidate_answer": reply, "sources": [], "chitchat_count": count}


async def unknown_node(state: AgentState) -> dict:
    return {"candidate_answer": UNKNOWN_REPLY, "sources": []}

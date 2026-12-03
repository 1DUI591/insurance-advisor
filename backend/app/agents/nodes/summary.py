"""汇总节点：确定最终回答并写入会话消息"""

from langchain_core.messages import AIMessage

from app.agents.state import AgentState


async def summary_node(state: AgentState) -> dict:
    answer = state.get("final_answer") or state.get("candidate_answer") or ""
    return {"final_answer": answer, "messages": [AIMessage(content=answer)]}

"""对话路由：SSE 流式输出（不走统一响应包装）"""

import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.core.deps import get_current_user
from app.core.exceptions import BizException
from app.models.user import User
from app.schemas.chat import ChatRequest
from app.services.chat_service import stream_chat

router = APIRouter(prefix="/api", tags=["对话"])


@router.post("/chat")
async def chat(
    payload: ChatRequest, user: User = Depends(get_current_user)
) -> StreamingResponse:
    async def event_generator():
        try:
            async for event in stream_chat(user.id, payload.session_id, payload.question):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except BizException as exc:
            data = {"type": "error", "message": exc.message}
            yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
        except Exception:
            data = {"type": "error", "message": "对话服务暂时不可用，请稍后重试"}
            yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

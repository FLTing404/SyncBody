"""
聊天 API 路由 — 核心对话端点
"""
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from app.models.schemas import ChatRequest, ChatResponse
from app.agent.health_agent import get_agent
from app.services.health_service import HealthService

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/send", response_model=ChatResponse)
async def send_message(req: ChatRequest):
    """
    发送消息给 AI 健康助手
    POST /api/chat/send
    { "message": "我今天走了多少步？", "session_id": "abc123", "user_id": "flt" }
    """
    try:
        agent = get_agent()
        result = await agent.chat(
            message=req.message,
            session_id=req.session_id or "default",
            user_id=req.user_id,
            city=req.city or "",
            language=req.language or "en",
        )
        return ChatResponse(**result)
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e}\n\n{tb}")


@router.post("/stream")
async def stream_message(req: ChatRequest):
    """
    SSE 流式聊天 — 逐字返回 AI 回复

    POST /api/chat/stream
    """
    agent = get_agent()

    async def event_stream():
        try:
            async for chunk in agent.chat_stream(
                message=req.message,
                session_id=req.session_id or "default",
                user_id=req.user_id,
                city=req.city or "",
            ):
                yield f"data: {json.dumps({'text': chunk})}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )

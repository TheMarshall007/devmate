from fastapi import APIRouter, HTTPException
import logging

from app.infrastructure.llm.router import choose_model
from app.infrastructure.llm.client import chat_with_model
from app.schemas.chat import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        logger.info(f"Chat request: task_type='{request.task_type}', prompt length={len(request.prompt)}")
        model = choose_model(request.task_type)
        content = chat_with_model(model=model, prompt=request.prompt)
        logger.info(f"Chat response: model='{model}', content length={len(content)}")
        return ChatResponse(model=model, content=content)
    except Exception as exc:
        logger.error(f"Error in chat route: {str(exc)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc
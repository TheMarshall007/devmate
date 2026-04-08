from fastapi import APIRouter, HTTPException

from app.core.model_router import choose_model
from app.core.ollama_client import chat_with_model
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        model = choose_model(request.task_type)
        content = chat_with_model(model=model, prompt=request.prompt)
        return ChatResponse(model=model, content=content)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
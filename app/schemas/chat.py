from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    task_type: str = Field(default="chat", min_length=1)


class ChatResponse(BaseModel):
    model: str
    content: str
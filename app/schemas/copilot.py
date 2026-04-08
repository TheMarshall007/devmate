from pydantic import BaseModel, Field


class ProjectChatRequest(BaseModel):
    project_path: str = Field(..., min_length=1)
    prompt: str = Field(..., min_length=1)
    task_type: str = Field(default="chat", min_length=1)
    max_files: int = Field(default=5, ge=1, le=20)


class ProjectChatResponse(BaseModel):
    model: str
    used_files: list[str]
    content: str
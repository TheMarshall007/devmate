from pydantic import BaseModel, Field


class RewriteFileRequest(BaseModel):
    project_path: str = Field(..., min_length=1)
    file_path: str = Field(..., min_length=1)
    instruction: str = Field(..., min_length=1)
    task_type: str = Field(default="edit", min_length=1)
    max_context_files: int = Field(default=5, ge=1, le=20)
    apply: bool = False


class RewriteFileResponse(BaseModel):
    model: str
    file_path: str
    backup_path: str | None = None
    written: bool
    used_files: list[str]
    content_preview: str
    diff: str
    validation_warnings: list[str]
from pydantic import BaseModel, Field


class DiagnoseCommandRequest(BaseModel):
    project_path: str = Field(..., min_length=1)
    command: str = Field(..., min_length=1)
    task_type: str = Field(default="diagnose", min_length=1)
    timeout_seconds: int = Field(default=60, ge=1, le=600)
    max_context_files: int = Field(default=5, ge=1, le=20)
    allow_dangerous: bool = False


class DiagnoseCommandResponse(BaseModel):
    model: str
    command: str
    cwd: str
    returncode: int
    success: bool
    blocked: bool
    block_reason: str | None = None
    stdout_preview: str
    stderr_preview: str
    used_files: list[str]
    diagnosis: str
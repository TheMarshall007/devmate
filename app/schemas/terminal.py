from pydantic import BaseModel, Field


class RunCommandRequest(BaseModel):
    project_path: str = Field(..., min_length=1)
    command: str = Field(..., min_length=1)
    timeout_seconds: int = Field(default=60, ge=1, le=600)
    allow_dangerous: bool = False


class RunCommandResponse(BaseModel):
    command: str
    cwd: str
    returncode: int
    stdout: str
    stderr: str
    success: bool
    blocked: bool = False
    block_reason: str | None = None
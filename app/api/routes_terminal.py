from fastapi import APIRouter, HTTPException

from app.core.terminal_tools import run_command
from app.schemas.terminal import RunCommandRequest, RunCommandResponse

router = APIRouter(prefix="/terminal", tags=["terminal"])


@router.post("/run", response_model=RunCommandResponse)
def terminal_run(request: RunCommandRequest) -> RunCommandResponse:
    try:
        result = run_command(
            command=request.command,
            cwd=request.project_path,
            timeout_seconds=request.timeout_seconds,
            allow_dangerous=request.allow_dangerous,
        )
        return RunCommandResponse(**result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
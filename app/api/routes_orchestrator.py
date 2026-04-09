from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.orchestrator.orchestrator import orchestrate

router = APIRouter(prefix="/copilot", tags=["copilot"])


class OrchestrateRequest(BaseModel):
    project_path: str = Field(..., min_length=1)
    prompt: str = Field(..., min_length=1)


@router.post("/orchestrate")
def orchestrate_route(request: OrchestrateRequest):
    try:
        return orchestrate(
            prompt=request.prompt,
            project_path=request.project_path,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
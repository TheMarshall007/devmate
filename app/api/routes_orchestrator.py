from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import logging

from app.core.orchestrator.orchestrator import orchestrate

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/copilot", tags=["copilot"])


class OrchestrateRequest(BaseModel):
    project_path: str = Field(..., min_length=1)
    prompt: str = Field(..., min_length=1)


@router.post("/orchestrate")
def orchestrate_route(request: OrchestrateRequest):
    try:
        logger.info(f"Orchestrate request: prompt='{request.prompt}', project_path='{request.project_path}'")
        return orchestrate(
            prompt=request.prompt,
            project_path=request.project_path,
        )
    except Exception as exc:
        logger.error(f"Error in orchestrate_route: {str(exc)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc
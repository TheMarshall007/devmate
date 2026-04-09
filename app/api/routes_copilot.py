from fastapi import APIRouter, HTTPException
import logging

from app.infrastructure.llm.router import choose_model
from app.infrastructure.llm.client import chat_with_model
from app.domain.services.context_builder import build_project_context
from app.schemas.copilot import ProjectChatRequest, ProjectChatResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/copilot", tags=["copilot"])


@router.post("/project-chat", response_model=ProjectChatResponse)
def project_chat(request: ProjectChatRequest) -> ProjectChatResponse:
    try:
        logger.info(f"Project chat request: task_type='{request.task_type}', project_path='{request.project_path}', max_files={request.max_files}")
        model = choose_model(request.task_type)
        used_files, context = build_project_context(
            project_path=request.project_path,
            prompt=request.prompt,
            max_files=request.max_files,
        )

        full_prompt = (
            "You are a local software development copilot.\n"
            "Use the project context below to answer the user's request.\n"
            "Be practical, specific, and reference the provided files when relevant.\n\n"
            f"USER REQUEST:\n{request.prompt}\n\n"
            f"PROJECT CONTEXT:\n{context}\n"
        )

        content = chat_with_model(model=model, prompt=full_prompt)
        logger.info(f"Project chat response: model='{model}', used_files={len(used_files)}, content length={len(content)}")
        return ProjectChatResponse(
            model=model,
            used_files=used_files,
            content=content,
        )
    except Exception as exc:
        logger.error(f"Error in project_chat route: {str(exc)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc
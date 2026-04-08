from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.core.diff_utils import generate_diff, truncate_diff
from app.core.file_tools import read_file, write_file
from app.core.model_router import choose_model
from app.core.ollama_client import chat_with_model
from app.core.resolvers.context_resolver import build_project_context
from app.schemas.edit import RewriteFileRequest, RewriteFileResponse

router = APIRouter(prefix="/copilot", tags=["copilot-edit"])


def sanitize_model_output(content: str) -> str:
    cleaned = content.strip()

    if cleaned.startswith("```python"):
        cleaned = cleaned[len("```python"):].strip()
    elif cleaned.startswith("```"):
        cleaned = cleaned[len("```"):].strip()

    if cleaned.endswith("```"):
        cleaned = cleaned[:-3].strip()

    return cleaned


def validate_rewrite(original_content: str, new_content: str, instruction: str) -> list[str]:
    warnings: list[str] = []

    if not new_content.strip():
        warnings.append("Model returned empty content.")

    if len(original_content.strip()) > 0 and len(new_content.strip()) == 0:
        warnings.append("Original file had content, but rewritten file is empty.")

    instruction_lower = instruction.lower()
    original_lower = original_content.lower()
    new_lower = new_content.lower()

    # Tokens que fazem parte da estrutura atual e DEVEM ser preservados
    must_preserve_tokens = [
        "choose_model",
        "default_model_by_task",
    ]

    for token in must_preserve_tokens:
        if token in original_lower and token not in new_lower:
            warnings.append(
                f"The rewritten file removed an important existing token: '{token}'."
            )

    # Só alerta se a instrução pede preservar comportamento,
    # mas a resposta parece genérica demais
    suspicious_generic_tokens = [
        "task1",
        "task2",
        "model1",
        "model2",
        "modela",
        "modelb",
    ]

    for token in suspicious_generic_tokens:
        if token in new_lower:
            warnings.append(
                f"The rewritten content contains suspicious generic placeholder token: '{token}'."
            )

    if len(original_content.strip()) > 0:
        original_len = len(original_content.strip())
        new_len = len(new_content.strip())

        if new_len < original_len * 0.3:
            warnings.append("Rewritten content is much shorter than the original file.")

        if new_len > original_len * 3:
            warnings.append("Rewritten content is much larger than the original file.")

    return warnings

@router.post("/rewrite-file", response_model=RewriteFileResponse)
def rewrite_file(request: RewriteFileRequest) -> RewriteFileResponse:
    try:
        model = choose_model(request.task_type)

        original_content = read_file(request.file_path)

        used_files, project_context = build_project_context(
            project_path=request.project_path,
            prompt=request.instruction,
            target_file=request.file_path,
            max_files=request.max_context_files,
        )

        system_prompt = (
            "You are editing an existing source code file.\n\n"
            "STRICT RULES:\n"
            "- Return ONLY the final full file content.\n"
            "- Do NOT use markdown code fences.\n"
            "- Do NOT explain anything.\n\n"
            "CRITICAL:\n"
            "- You MUST preserve the existing behavior of the file.\n"
            "- You MUST base your changes on the CURRENT FILE CONTENT.\n"
            "- Do NOT invent placeholder values such as task1, task2, model1, model2.\n"
            "- Do NOT replace real project values with generic examples.\n"
            "- Do NOT remove existing functionality unless explicitly instructed.\n\n"
            "EDITING RULE:\n"
            "- Apply ONLY the minimal changes required by the instruction.\n"
            "- Reuse existing constants, imports, and logic whenever possible.\n"
            "- If creating a new constant, derive it from the current implementation instead of inventing fake values.\n"
        )

        prompt = (
            f"PROJECT PATH:\n{request.project_path}\n\n"
            f"TARGET FILE:\n{request.file_path}\n\n"
            f"USER INSTRUCTION:\n{request.instruction}\n\n"
            "IMPORTANT EDITING EXPECTATIONS:\n"
            "- Preserve the current behavior.\n"
            "- Use the current file as the source of truth.\n"
            "- If you create MODEL_CONFIG, it must reflect the current real routing behavior.\n"
            "- Do not invent fake mappings like task1/model1.\n"
            "- Keep DEFAULT_MODEL_BY_TASK import if it is still needed.\n\n"
            f"PROJECT CONTEXT:\n{project_context}\n\n"
            f"CURRENT FILE CONTENT:\n{original_content}\n"
        )

        new_content = chat_with_model(
            model=model,
            prompt=prompt,
            system_prompt=system_prompt,
        )

        new_content = sanitize_model_output(new_content)

        if not new_content.strip():
            raise ValueError("Model returned empty content for file rewrite.")

        warnings = validate_rewrite(
            original_content=original_content,
            new_content=new_content,
            instruction=request.instruction,
        )

        diff = generate_diff(
            old_content=original_content,
            new_content=new_content,
            file_path=request.file_path,
        )

        diff = truncate_diff(diff)

        backup_path = None
        written = False

        if request.apply and not warnings:
            result = write_file(
                file_path=request.file_path,
                content=new_content,
                create_backup=True,
            )
            backup_path = result["backup_path"]
            written = result["written"]

        preview = new_content[:500]

        return RewriteFileResponse(
            model=model,
            file_path=str(Path(request.file_path).resolve()),
            backup_path=backup_path,
            written=written,
            used_files=used_files,
            content_preview=preview,
            diff=diff,
            validation_warnings=warnings,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
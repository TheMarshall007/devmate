from pathlib import Path

from app.core.diff_utils import generate_diff, truncate_diff
from app.core.file_tools import read_file, write_file
from app.core.model_router import choose_model
from app.core.ollama_client import chat_with_model
from app.core.resolvers.context_resolver import build_project_context


def sanitize_model_output(content: str) -> str:
    cleaned = content.strip()

    if cleaned.startswith("```python"):
        cleaned = cleaned[len("```python"):].strip()
    elif cleaned.startswith("```"):
        cleaned = cleaned[len("```"):].strip()

    if cleaned.endswith("```"):
        cleaned = cleaned[:-3].strip()

    return cleaned


def _count_occurrences(content: str, token: str) -> int:
    return content.count(token)


def detect_fastapi_prefix_duplication(original_content: str, new_content: str) -> list[str]:
    warnings: list[str] = []

    original_router_prefix_count = _count_occurrences(original_content, "APIRouter(prefix=")
    new_include_prefix_count = _count_occurrences(new_content, ".include_router(") and _count_occurrences(
        new_content, "include_router("
    )

    # Heurística específica:
    # se já há APIRouter(prefix=...) nos arquivos de rota e a LLM adiciona prefix=
    # diretamente em app.include_router(...), há forte chance de duplicar /copilot/copilot,
    # /api/api etc.
    if original_router_prefix_count > 0 and "include_router(" in new_content and "prefix=" in new_content:
        warnings.append(
            "Possible FastAPI route prefix duplication detected. "
            "The rewrite added 'prefix=' in include_router(...) while the project already uses APIRouter(prefix=...)."
        )

    return warnings


def detect_duplicate_router_registration(original_content: str, new_content: str) -> list[str]:
    warnings: list[str] = []

    router_vars = [
        "health_router",
        "chat_router",
        "copilot_router",
        "orchestrator_router",
    ]

    for router_var in router_vars:
        old_count = _count_occurrences(original_content, f"include_router({router_var}")
        new_count = _count_occurrences(new_content, f"include_router({router_var}")

        if new_count > old_count + 1:
            warnings.append(
                f"Possible duplicated router registration detected for '{router_var}'."
            )

    return warnings


def detect_suspicious_config_duplication(original_content: str, new_content: str) -> list[str]:
    warnings: list[str] = []

    suspicious_tokens = [
        'tags=["copilot"]',
        "prefix=\"/copilot\"",
        "prefix='/copilot'",
        'prefix="/api"',
        "prefix='/api'",
    ]

    for token in suspicious_tokens:
        old_count = _count_occurrences(original_content, token)
        new_count = _count_occurrences(new_content, token)

        if new_count > old_count:
            warnings.append(
                f"Suspicious duplicated configuration detected: {token}"
            )

    return warnings


def validate_rewrite(original_content: str, new_content: str, instruction: str) -> list[str]:
    warnings: list[str] = []

    if not new_content.strip():
        warnings.append("Model returned empty content.")

    if len(original_content.strip()) > 0 and len(new_content.strip()) == 0:
        warnings.append("Original file had content, but rewritten file is empty.")

    instruction_lower = instruction.lower()
    original_lower = original_content.lower()
    new_lower = new_content.lower()

    must_preserve_tokens = [
        "choose_model",
        "default_model_by_task",
    ]

    for token in must_preserve_tokens:
        if token in original_lower and token not in new_lower:
            warnings.append(
                f"The rewritten file removed an important existing token: '{token}'."
            )

    suspicious_generic_tokens = [
        "task1",
        "task2",
        "model1",
        "model2",
        "modela",
        "modelb",
        "/path/to/project",
        "c:/path/to/project",
        "c:\\path\\to\\project",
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

    # Heurísticas semânticas iniciais
    warnings.extend(detect_fastapi_prefix_duplication(original_content, new_content))
    warnings.extend(detect_duplicate_router_registration(original_content, new_content))
    warnings.extend(detect_suspicious_config_duplication(original_content, new_content))

    # Se a instrução pedia explicitamente não mudar comportamento, endurece o modo seguro
    if "sem mudar o comportamento" in instruction_lower or "without changing behavior" in instruction_lower:
        if original_content.strip() != new_content.strip():
            if "include_router(" in original_content and "include_router(" in new_content:
                original_lines = [line.strip() for line in original_content.splitlines() if "include_router(" in line]
                new_lines = [line.strip() for line in new_content.splitlines() if "include_router(" in line]

                if set(original_lines) != set(new_lines):
                    warnings.append(
                        "Router registration semantics changed while the instruction requested preserving behavior."
                    )

    # remove duplicados preservando ordem
    deduped: list[str] = []
    seen = set()
    for warning in warnings:
        if warning not in seen:
            seen.add(warning)
            deduped.append(warning)

    return deduped


def rewrite_file_action(params: dict) -> dict:
    project_path = params["project_path"]
    file_path = params["file_path"]
    instruction = params["instruction"]
    task_type = params.get("task_type", "edit")
    max_context_files = params.get("max_context_files", 5)

    # safe apply por padrão:
    # só aplica se o usuário pediu apply=True E nenhuma validação relevante disparou
    requested_apply = params.get("apply", False)

    model = choose_model(task_type)

    original_content = read_file(file_path)

    used_files, project_context = build_project_context(
        project_path=project_path,
        prompt=instruction,
        target_file=file_path,
        max_files=max_context_files,
    )

    system_prompt = (
        "You are editing an existing source code file.\n\n"
        "STRICT RULES:\n"
        "- Return ONLY the final full file content.\n"
        "- Do NOT use markdown code fences.\n"
        "- Do NOT explain anything.\n\n"
        "CRITICAL:\n"
        "- You MUST preserve the existing behavior of the file unless the instruction explicitly requires changing behavior.\n"
        "- You MUST base your changes on the CURRENT FILE CONTENT.\n"
        "- Do NOT invent placeholder values such as task1, task2, model1, model2.\n"
        "- Do NOT replace real project values with generic examples.\n"
        "- Do NOT remove existing functionality unless explicitly instructed.\n"
        "- If the file already contains route prefixes or configuration, do not duplicate them in another layer.\n\n"
        "EDITING RULE:\n"
        "- Apply ONLY the minimal changes required by the instruction.\n"
        "- Reuse existing constants, imports, and logic whenever possible.\n"
        "- Keep the existing architecture style.\n"
        "- Preserve imports, route structure, and registration semantics unless explicitly required to change them.\n"
    )

    prompt = (
        f"PROJECT PATH:\n{project_path}\n\n"
        f"TARGET FILE:\n{file_path}\n\n"
        f"USER INSTRUCTION:\n{instruction}\n\n"
        "IMPORTANT EDITING EXPECTATIONS:\n"
        "- Preserve the current behavior.\n"
        "- Use the current file as the source of truth.\n"
        "- Do not duplicate route prefixes, tags, or router configuration that already exists elsewhere.\n"
        "- Do not invent fake mappings or placeholder values.\n"
        "- Keep the architecture consistent with the current project.\n\n"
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
        instruction=instruction,
    )

    diff = generate_diff(
        old_content=original_content,
        new_content=new_content,
        file_path=file_path,
    )

    diff = truncate_diff(diff)

    backup_path = None
    written = False
    blocked_by_safe_apply = False

    allow_apply = requested_apply and not warnings

    if requested_apply and warnings:
        blocked_by_safe_apply = True

    if allow_apply:
        result = write_file(
            file_path=file_path,
            content=new_content,
            create_backup=True,
        )
        backup_path = result["backup_path"]
        written = result["written"]

    preview = new_content[:500]

    return {
        "success": True,
        "model": model,
        "file_path": str(Path(file_path).resolve()),
        "backup_path": backup_path,
        "written": written,
        "requested_apply": requested_apply,
        "blocked_by_safe_apply": blocked_by_safe_apply,
        "used_files": used_files,
        "content_preview": preview,
        "diff": diff,
        "validation_warnings": warnings,
    }
from pathlib import Path

from app.core.orchestrator.models import ExecutionPlan


PLACEHOLDER_PATH_PREFIXES = [
    "/path/to/project",
    "C:/path/to/project",
    "C:\\path\\to\\project",
]


def _replace_project_placeholder(value: str, root: Path) -> str:
    normalized = value

    for prefix in PLACEHOLDER_PATH_PREFIXES:
        if normalized.startswith(prefix):
            suffix = normalized[len(prefix):].lstrip("/\\")
            return str((root / suffix).resolve())

    return normalized


def _normalize_path_inside_project(raw_path: str, root: Path) -> str:
    """
    Normaliza qualquer path recebido da LLM para ficar dentro do projeto.
    Estratégia:
    1) corrige placeholders conhecidos
    2) se vier absoluto fora do projeto, tenta reaproveitar o sufixo relativo
    3) se não der, cai para o nome do arquivo/pasta
    4) se vier relativo, resolve relativo ao root
    """
    normalized = _replace_project_placeholder(raw_path, root)
    p = Path(normalized)

    if p.is_absolute():
        try:
            p.relative_to(root)
            return str(p.resolve())
        except ValueError:
            parts_lower = [part.lower() for part in p.parts]
            root_name_lower = root.name.lower()

            if root_name_lower in parts_lower:
                idx = parts_lower.index(root_name_lower)
                suffix_parts = p.parts[idx + 1 :]
                if suffix_parts:
                    return str((root.joinpath(*suffix_parts)).resolve())

            return str((root / p.name).resolve())

    return str((root / p).resolve())


def normalize_plan(plan: ExecutionPlan, project_path: str) -> ExecutionPlan:
    root = Path(project_path).resolve()

    for step in plan.steps:
        params = step.params or {}

        if "instructions" in params and "instruction" not in params:
            params["instruction"] = params.pop("instructions")

        if step.action in {
            "rewrite_file",
            "run_terminal",
            "diagnose_command",
            "run_fastapi_validation",
        }:
            params["project_path"] = str(root)

        if step.action == "rewrite_file":
            file_path = params.get("file_path")
            if file_path and isinstance(file_path, str):
                params["file_path"] = _normalize_path_inside_project(file_path, root)

        if step.action == "create_directory":
            directory_path = params.get("directory_path")
            if directory_path and isinstance(directory_path, str):
                params["directory_path"] = _normalize_path_inside_project(
                    directory_path, root
                )

        step.params = params

    return plan
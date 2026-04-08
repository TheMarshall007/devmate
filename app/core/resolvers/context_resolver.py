from pathlib import Path

from app.core.file_tools import read_file
from app.core.project_context import rank_candidate_files, resolve_python_imports
from app.core.resolvers.ts_import_resolver import resolve_ts_imports
from app.core.resolvers.java_import_resolver import resolve_java_imports


def resolve_related_files(target_file: str, project_path: str) -> list[str]:
    target = Path(target_file).resolve()
    suffix = target.suffix.lower()

    if suffix in {".ts", ".tsx", ".js", ".jsx"}:
        return resolve_ts_imports(str(target), project_path)

    if suffix == ".py":
        return resolve_python_imports(str(target), project_path)

    if suffix == ".java":
        return resolve_java_imports(str(target), project_path)

    return []


def build_project_context(
    project_path: str,
    prompt: str,
    target_file: str,
    max_files: int = 5
) -> tuple[list[str], str]:
    target_file_resolved = str(Path(target_file).resolve())

    related_files = resolve_related_files(target_file_resolved, project_path)
    search_related = rank_candidate_files(project_path, prompt, limit=max_files * 2)

    ordered_candidates: list[str] = []

    def add_unique(path: str) -> None:
        if path not in ordered_candidates:
            ordered_candidates.append(path)

    add_unique(target_file_resolved)

    for path in related_files:
        add_unique(path)

    for path in search_related:
        add_unique(path)

    file_sections: list[str] = []
    used_files: list[str] = []

    for file_path in ordered_candidates:
        try:
            content = read_file(file_path)
        except Exception:
            continue

        truncated_content = content[:6000]

        file_sections.append(
            f"FILE: {file_path}\n"
            f"CONTENT:\n{truncated_content}\n"
        )
        used_files.append(file_path)

        if len(used_files) >= max_files:
            break

    context = "\n\n".join(file_sections)
    return used_files, context
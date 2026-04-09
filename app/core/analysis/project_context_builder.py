from __future__ import annotations

from pathlib import Path
from typing import List

from pydantic import BaseModel, Field

from app.core.analysis.project_profile import ProjectProfile
from app.core.file_tools import read_file


MAX_FILE_PREVIEW_CHARS = 4000
MAX_FILES_IN_CONTEXT = 8


class ContextFile(BaseModel):
    path: str
    reason: str
    content_preview: str


class ProjectContext(BaseModel):
    summary: str
    selected_files: List[ContextFile] = Field(default_factory=list)


def _safe_read_preview(file_path: Path, max_chars: int = MAX_FILE_PREVIEW_CHARS) -> str:
    try:
        content = read_file(str(file_path))
        return content[:max_chars]
    except Exception as exc:
        return f"<<FAILED TO READ FILE: {exc}>>"


def _pick_candidate_files(profile: ProjectProfile) -> list[tuple[str, str]]:
    candidates: list[tuple[str, str]] = []

    files = set(profile.detected_files)

    def add_if_exists(path: str, reason: str) -> None:
        if path in files:
            candidates.append((path, reason))

    # entrypoint principal
    add_if_exists("main.py", "Main application entrypoint")

    # rotas / api
    for path in sorted(files):
        if path.startswith("app/api/routes_") and path.endswith(".py"):
            candidates.append((path, "API route definition"))

    # orchestrator
    for important in [
        "app/core/orchestrator/orchestrator.py",
        "app/core/orchestrator/action_registry.py",
    ]:
        add_if_exists(important, "Core orchestrator file")

    # actions
    for path in sorted(files):
        if path.startswith("app/core/actions/") and path.endswith(".py"):
            candidates.append((path, "Registered internal action"))

    # analysis
    for important in [
        "app/core/analysis/project_analyzer.py",
        "app/core/analysis/project_profile.py",
    ]:
        add_if_exists(important, "Project analysis file")

    # schemas podem ajudar em mudanças de API
    for path in sorted(files):
        if path.startswith("app/schemas/") and path.endswith(".py"):
            candidates.append((path, "Schema definition"))

    # remove duplicados preservando ordem
    seen = set()
    unique_candidates = []
    for item in candidates:
        if item[0] not in seen:
            seen.add(item[0])
            unique_candidates.append(item)

    return unique_candidates[:MAX_FILES_IN_CONTEXT]


def build_project_context(project_path: str, profile: ProjectProfile) -> ProjectContext:
    root = Path(project_path).resolve()

    candidates = _pick_candidate_files(profile)

    selected_files: list[ContextFile] = []

    for relative_path, reason in candidates:
        absolute_path = root / relative_path
        preview = _safe_read_preview(absolute_path)

        selected_files.append(
            ContextFile(
                path=relative_path,
                reason=reason,
                content_preview=preview,
            )
        )

    summary_parts = [
        f"language={profile.language}",
        f"framework={profile.framework}",
        f"architecture_style={profile.architecture_style}",
        f"source_root={profile.source_root}",
    ]

    return ProjectContext(
        summary=", ".join(summary_parts),
        selected_files=selected_files,
    )
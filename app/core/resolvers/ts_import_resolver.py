from __future__ import annotations

import re
from pathlib import Path


TS_EXTENSIONS = [".ts", ".tsx", ".js", ".jsx"]


def _try_resolve_ts_candidate(base_path: Path) -> list[Path]:
    candidates: list[Path] = []

    for ext in TS_EXTENSIONS:
        file_candidate = base_path.with_suffix(ext)
        if file_candidate.exists() and file_candidate.is_file():
            candidates.append(file_candidate)

    if base_path.exists() and base_path.is_file():
        candidates.append(base_path)

    if base_path.exists() and base_path.is_dir():
        for ext in TS_EXTENSIONS:
            index_candidate = base_path / f"index{ext}"
            if index_candidate.exists() and index_candidate.is_file():
                candidates.append(index_candidate)

    return candidates


def resolve_ts_imports(file_path: str, project_path: str) -> list[str]:
    resolved_files: list[str] = []

    try:
        content = Path(file_path).read_text(encoding="utf-8")
    except Exception:
        return resolved_files

    current_file = Path(file_path).resolve()
    project_root = Path(project_path).resolve()

    import_matches = re.findall(
        r'import\s+(?:type\s+)?(?:[^"\']+)\s+from\s+["\']([^"\']+)["\']',
        content
    )

    for import_path in import_matches:
        candidates: list[Path] = []

        # relativo
        if import_path.startswith("."):
            base_candidate = (current_file.parent / import_path).resolve()
            candidates.extend(_try_resolve_ts_candidate(base_candidate))

        # alias simples "@/..."
        elif import_path.startswith("@/"):
            alias_relative = import_path[2:]
            base_candidate = (project_root / "src" / alias_relative).resolve()
            candidates.extend(_try_resolve_ts_candidate(base_candidate))

        # alias simples "src/..."
        elif import_path.startswith("src/"):
            alias_relative = import_path[4:]
            base_candidate = (project_root / "src" / alias_relative).resolve()
            candidates.extend(_try_resolve_ts_candidate(base_candidate))

        for candidate in candidates:
            candidate_str = str(candidate)
            if candidate_str not in resolved_files:
                resolved_files.append(candidate_str)

    return resolved_files
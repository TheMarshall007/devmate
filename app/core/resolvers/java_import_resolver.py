from __future__ import annotations

import re
from pathlib import Path


def resolve_java_imports(file_path: str, project_path: str) -> list[str]:
    resolved_files: list[str] = []

    try:
        content = Path(file_path).read_text(encoding="utf-8")
    except Exception:
        return resolved_files

    project_root = Path(project_path).resolve()

    import_matches = re.findall(r'import\s+([a-zA-Z0-9_.]+);', content)

    java_roots = [
        project_root / "src" / "main" / "java",
        project_root / "src" / "test" / "java",
    ]

    for import_name in import_matches:
        # ignora libs externas
        if import_name.startswith("java.") or import_name.startswith("javax.") or import_name.startswith("org.springframework."):
            continue

        relative_parts = import_name.split(".")
        relative_path = Path(*relative_parts).with_suffix(".java")

        for java_root in java_roots:
            candidate = java_root / relative_path
            if candidate.exists() and candidate.is_file():
                candidate_str = str(candidate.resolve())
                if candidate_str not in resolved_files:
                    resolved_files.append(candidate_str)

    return resolved_files
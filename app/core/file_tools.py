from __future__ import annotations

from pathlib import Path
from typing import Iterable


IGNORED_DIRS = {
    ".git",
    ".idea",
    ".vscode",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    ".next",
    ".turbo",
    "coverage",
}

TEXT_FILE_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".java",
    ".kt",
    ".kts",
    ".json",
    ".yaml",
    ".yml",
    ".xml",
    ".html",
    ".css",
    ".scss",
    ".md",
    ".sql",
    ".properties",
    ".env",
    ".txt",
}


def _is_ignored(path: Path) -> bool:
    return any(part in IGNORED_DIRS for part in path.parts)


def _iter_files(root_path: Path) -> Iterable[Path]:
    for path in root_path.rglob("*"):
        if path.is_file() and not _is_ignored(path):
            yield path


def list_project_files(root_path: str, max_files: int = 200) -> list[str]:
    root = Path(root_path).resolve()

    if not root.exists():
        raise FileNotFoundError(f"Project path not found: {root}")

    if not root.is_dir():
        raise NotADirectoryError(f"Project path is not a directory: {root}")

    files: list[str] = []

    for path in _iter_files(root):
        files.append(str(path))
        if len(files) >= max_files:
            break

    return files


def read_file(file_path: str) -> str:
    path = Path(file_path).resolve()

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if not path.is_file():
        raise IsADirectoryError(f"Path is not a file: {path}")

    return path.read_text(encoding="utf-8")


def search_in_project(root_path: str, query: str, max_results: int = 20) -> list[dict]:
    root = Path(root_path).resolve()

    if not root.exists():
        raise FileNotFoundError(f"Project path not found: {root}")

    if not root.is_dir():
        raise NotADirectoryError(f"Project path is not a directory: {root}")

    query_lower = query.lower()
    results: list[dict] = []

    for path in _iter_files(root):
        if path.suffix.lower() not in TEXT_FILE_EXTENSIONS:
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        lines = content.splitlines()

        for line_number, line in enumerate(lines, start=1):
            if query_lower in line.lower():
                results.append(
                    {
                        "file_path": str(path),
                        "line_number": line_number,
                        "line": line.strip(),
                    }
                )
                if len(results) >= max_results:
                    return results

    return results

def write_file(file_path: str, content: str, create_backup: bool = True) -> dict:
    path = Path(file_path).resolve()

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if not path.is_file():
        raise IsADirectoryError(f"Path is not a file: {path}")

    backup_path = None

    if create_backup:
        backup_path = f"{path}.bak"
        original_content = path.read_text(encoding="utf-8")
        Path(backup_path).write_text(original_content, encoding="utf-8")

    path.write_text(content, encoding="utf-8")

    return {
        "file_path": str(path),
        "backup_path": backup_path,
        "written": True,
    }
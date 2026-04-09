from __future__ import annotations

from pathlib import Path


def create_directory(dir_path: str) -> dict:
    path = Path(dir_path).resolve()
    existed_before = path.exists()

    path.mkdir(parents=True, exist_ok=True)

    return {
        "directory_path": str(path),
        "created": True,
        "already_existed": existed_before,
    }
from __future__ import annotations

import subprocess
from pathlib import Path


DANGEROUS_PATTERNS = [
    " rm ",
    "rm ",
    "del ",
    "rmdir ",
    "move ",
    "ren ",
    "git reset --hard",
    "git clean -fd",
    "remove-item ",
]


def is_dangerous_command(command: str) -> tuple[bool, str | None]:
    normalized = f" {command.strip().lower()} "

    for pattern in DANGEROUS_PATTERNS:
        if pattern in normalized:
            return True, f"Blocked potentially dangerous command pattern: '{pattern.strip()}'"

    return False, None


def run_command(
    command: str,
    cwd: str,
    timeout_seconds: int = 60,
    allow_dangerous: bool = False,
) -> dict:
    cwd_path = Path(cwd).resolve()

    if not cwd_path.exists():
        raise FileNotFoundError(f"Project path not found: {cwd_path}")

    if not cwd_path.is_dir():
        raise NotADirectoryError(f"Project path is not a directory: {cwd_path}")

    dangerous, reason = is_dangerous_command(command)
    if dangerous and not allow_dangerous:
        return {
            "command": command,
            "cwd": str(cwd_path),
            "returncode": -1,
            "stdout": "",
            "stderr": "",
            "success": False,
            "blocked": True,
            "block_reason": reason,
        }

    process = subprocess.run(
        command,
        cwd=str(cwd_path),
        capture_output=True,
        text=True,
        shell=True,
        timeout=timeout_seconds,
    )

    return {
        "command": command,
        "cwd": str(cwd_path),
        "returncode": process.returncode,
        "stdout": process.stdout,
        "stderr": process.stderr,
        "success": process.returncode == 0,
        "blocked": False,
        "block_reason": None,
    }
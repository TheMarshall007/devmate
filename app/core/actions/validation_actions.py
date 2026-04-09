from __future__ import annotations

import subprocess
import time
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError, HTTPError


def _wait_for_healthcheck(url: str, timeout_seconds: int = 10, interval_seconds: float = 0.5) -> dict:
    start = time.time()
    attempts = 0
    last_error = None

    while time.time() - start < timeout_seconds:
        attempts += 1
        try:
            with urlopen(url, timeout=2) as response:
                body = response.read().decode("utf-8", errors="replace")
                return {
                    "healthy": True,
                    "status_code": response.status,
                    "body": body[:1000],
                    "attempts": attempts,
                }
        except (URLError, HTTPError, TimeoutError, OSError) as exc:
            last_error = str(exc)
            time.sleep(interval_seconds)

    return {
        "healthy": False,
        "status_code": None,
        "body": "",
        "attempts": attempts,
        "last_error": last_error,
    }


def run_fastapi_validation_action(params: dict) -> dict:
    project_path = Path(params["project_path"]).resolve()
    module = params.get("module", "main:app")
    host = params.get("host", "127.0.0.1")
    port = int(params.get("port", 8001))
    startup_timeout_seconds = int(params.get("startup_timeout_seconds", 10))
    health_path = params.get("health_path", "/health")

    if not project_path.exists():
        raise FileNotFoundError(f"Project path not found: {project_path}")

    if not project_path.is_dir():
        raise NotADirectoryError(f"Project path is not a directory: {project_path}")

    python_executable = _resolve_python_executable(project_path)

    command = [
        python_executable,
        "-m",
        "uvicorn",
        module,
        "--host",
        host,
        "--port",
        str(port),
    ]

    process = subprocess.Popen(
        command,
        cwd=str(project_path),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    health_url = f"http://{host}:{port}{health_path}"

    try:
        health_result = _wait_for_healthcheck(
            url=health_url,
            timeout_seconds=startup_timeout_seconds,
        )

        stdout = ""
        stderr = ""

        if process.stdout:
            try:
                stdout = process.stdout.read(2000)
            except Exception:
                stdout = ""

        if process.stderr:
            try:
                stderr = process.stderr.read(2000)
            except Exception:
                stderr = ""

        success = health_result["healthy"]

        return {
            "command": " ".join(command),
            "python_executable": python_executable,
            "cwd": str(project_path),
            "pid": process.pid,
            "success": success,
            "health_url": health_url,
            "healthcheck": health_result,
            "stdout_preview": stdout[:2000],
            "stderr_preview": stderr[:2000],
        }

    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


def _resolve_python_executable(project_path: Path) -> str:
    windows_venv_python = project_path / ".venv" / "Scripts" / "python.exe"
    unix_venv_python = project_path / ".venv" / "bin" / "python"

    if windows_venv_python.exists():
        return str(windows_venv_python)

    if unix_venv_python.exists():
        return str(unix_venv_python)

    return "python"
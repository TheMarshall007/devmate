"""Executor

Executes planned development actions.
"""

import subprocess
import os
from pathlib import Path
from typing import Dict, Any

from app.infrastructure.utils.file_tools import read_file, write_file


def execute_step(action: str, params: Dict[str, Any], project_path: str) -> Dict[str, Any]:
    """Execute a single step"""

    if action == "create_file":
        return _create_file(params, project_path)
    elif action == "edit_file":
        return _edit_file(params, project_path)
    elif action == "run_command":
        return _run_command(params, project_path)
    elif action == "analyze_code":
        return _analyze_code(params, project_path)
    elif action == "validate_project":
        return _validate_project(params, project_path)
    else:
        return {"status": "error", "message": f"Unknown action: {action}"}


def _create_file(params: Dict[str, Any], project_path: str) -> Dict[str, Any]:
    """Create a new file"""
    file_path = params.get("file_path")
    content = params.get("content", "")

    if not file_path:
        return {"status": "error", "message": "file_path required"}

    full_path = Path(project_path) / file_path
    full_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return {"status": "success", "message": f"File created: {file_path}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def _edit_file(params: Dict[str, Any], project_path: str) -> Dict[str, Any]:
    """Edit an existing file"""
    file_path = params.get("file_path")
    old_content = params.get("old_content", "")
    new_content = params.get("new_content", "")

    if not file_path:
        return {"status": "error", "message": "file_path required"}

    full_path = Path(project_path) / file_path

    try:
        current_content = read_file(str(full_path))

        # Simple replacement for now
        if old_content in current_content:
            updated_content = current_content.replace(old_content, new_content, 1)
            write_file(str(full_path), updated_content)
            return {"status": "success", "message": f"File edited: {file_path}"}
        else:
            return {"status": "error", "message": "Old content not found in file"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def _run_command(params: Dict[str, Any], project_path: str) -> Dict[str, Any]:
    """Run a terminal command"""
    command = params.get("command")

    if not command:
        return {"status": "error", "message": "command required"}

    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=30
        )
        return {
            "status": "success",
            "message": f"Command executed: {command}",
            "output": result.stdout,
            "error": result.stderr,
            "returncode": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {"status": "error", "message": "Command timed out"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def _analyze_code(params: Dict[str, Any], project_path: str) -> Dict[str, Any]:
    """Analyze code (placeholder)"""
    query = params.get("query", "")
    return {
        "status": "success",
        "message": f"Analysis completed for: {query}",
        "result": "Code analysis placeholder"
    }


def _validate_project(params: Dict[str, Any], project_path: str) -> Dict[str, Any]:
    """Validate project (placeholder)"""
    return {
        "status": "success",
        "message": "Project validation completed",
        "result": "Validation placeholder"
    }

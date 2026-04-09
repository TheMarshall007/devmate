"""Validator

Validates execution results and project state.
"""

from typing import Dict, Any
from pathlib import Path

from app.infrastructure.llm.router import choose_model
from app.infrastructure.llm.client import chat_with_model


def validate_step(action: str, params: Dict[str, Any], result: Dict[str, Any], project_path: str) -> Dict[str, Any]:
    """Validate the result of a step execution"""

    if result.get("status") != "success":
        return {"valid": False, "issues": [result.get("message", "Execution failed")]}

    # Basic validation based on action
    if action == "create_file":
        return _validate_file_creation(params, project_path)
    elif action == "edit_file":
        return _validate_file_edit(params, project_path)
    elif action == "run_command":
        return _validate_command(result)
    else:
        return {"valid": True, "issues": []}


def _validate_file_creation(params: Dict[str, Any], project_path: str) -> Dict[str, Any]:
    """Validate file creation"""
    file_path = params.get("file_path")
    if not file_path:
        return {"valid": False, "issues": ["No file_path specified"]}

    full_path = Path(project_path) / file_path
    if full_path.exists():
        return {"valid": True, "issues": []}
    else:
        return {"valid": False, "issues": ["File was not created"]}


def _validate_file_edit(params: Dict[str, Any], project_path: str) -> Dict[str, Any]:
    """Validate file edit"""
    file_path = params.get("file_path")
    if not file_path:
        return {"valid": False, "issues": ["No file_path specified"]}

    full_path = Path(project_path) / file_path
    if not full_path.exists():
        return {"valid": False, "issues": ["File does not exist"]}

    # Check if content was actually changed
    expected_content = params.get("new_content", "")
    if not expected_content:
        return {"valid": True, "issues": []}  # Assume success if no specific check

    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            content = f.read()
        if expected_content in content:
            return {"valid": True, "issues": []}
        else:
            return {"valid": False, "issues": ["Expected content not found in file"]}
    except Exception as e:
        return {"valid": False, "issues": [str(e)]}


def _validate_command(result: Dict[str, Any]) -> Dict[str, Any]:
    """Validate command execution"""
    returncode = result.get("returncode", -1)
    if returncode == 0:
        return {"valid": True, "issues": []}
    else:
        error = result.get("error", "Command failed")
        return {"valid": False, "issues": [error]}

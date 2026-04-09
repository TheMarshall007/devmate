from typing import Callable, Dict, Any

from app.core.actions.filesystem_actions import create_directory_action
from app.core.actions.terminal_actions import (
    run_terminal_action,
    diagnose_command_action,
)
from app.core.actions.code_actions import rewrite_file_action
from app.core.actions.validation_actions import run_fastapi_validation_action


class ActionRegistry:
    def __init__(self):
        self._actions: Dict[str, Callable[..., Any]] = {}

    def register(self, name: str, handler: Callable[..., Any]):
        self._actions[name] = handler

    def get(self, name: str) -> Callable[..., Any]:
        if name not in self._actions:
            raise ValueError(f"Ação '{name}' não registrada")
        return self._actions[name]


registry = ActionRegistry()

registry.register("create_directory", create_directory_action)
registry.register("run_terminal", run_terminal_action)
registry.register("diagnose_command", diagnose_command_action)
registry.register("rewrite_file", rewrite_file_action)
registry.register("run_fastapi_validation", run_fastapi_validation_action)
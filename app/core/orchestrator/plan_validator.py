from pathlib import Path

from app.core.orchestrator.models import ExecutionPlan


ALLOWED_ACTIONS = {
    "create_directory",
    "run_terminal",
    "diagnose_command",
    "rewrite_file",
    "run_fastapi_validation",
}


class PlanValidationError(Exception):
    pass


def _ensure_step_ids_are_sequential(plan: ExecutionPlan) -> None:
    expected = 1
    for step in plan.steps:
        if step.step_id != expected:
            raise PlanValidationError(
                f"Invalid step order. Expected step_id={expected}, got {step.step_id}"
            )
        expected += 1


def _validate_action(step_action: str) -> None:
    if step_action not in ALLOWED_ACTIONS:
        raise PlanValidationError(f"Action '{step_action}' is not allowed")


def _validate_path_inside_project(project_path: str, candidate_path: str) -> None:
    project_root = Path(project_path).resolve()
    target = Path(candidate_path).resolve()

    try:
        target.relative_to(project_root)
    except ValueError:
        raise PlanValidationError(
            f"Path '{target}' is outside the project root '{project_root}'"
        )


def validate_plan(plan: ExecutionPlan, project_path: str) -> ExecutionPlan:
    if not plan.steps:
        raise PlanValidationError("Plan has no steps")

    _ensure_step_ids_are_sequential(plan)

    for step in plan.steps:
        _validate_action(step.action)

        if step.action == "create_directory":
            directory_path = step.params.get("directory_path")
            if not directory_path:
                raise PlanValidationError("create_directory requires 'directory_path'")
            _validate_path_inside_project(project_path, directory_path)

        elif step.action == "rewrite_file":
            file_path = step.params.get("file_path")
            instruction = step.params.get("instruction")
            if not file_path:
                raise PlanValidationError("rewrite_file requires 'file_path'")
            if not instruction:
                raise PlanValidationError("rewrite_file requires 'instruction'")
            _validate_path_inside_project(project_path, file_path)

        elif step.action == "run_terminal":
            command = step.params.get("command")
            if not command:
                raise PlanValidationError("run_terminal requires 'command'")

        elif step.action == "diagnose_command":
            command = step.params.get("command")
            if not command:
                raise PlanValidationError("diagnose_command requires 'command'")

        elif step.action == "run_fastapi_validation":
            required = ["project_path", "module", "host", "port", "health_path"]
            for field in required:
                if field not in step.params:
                    raise PlanValidationError(
                        f"run_fastapi_validation requires '{field}'"
                    )

    return plan
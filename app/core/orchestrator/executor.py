from app.core.logging.execution_logger import append_log_event
from app.core.orchestrator.action_registry import registry
from app.core.orchestrator.models import ExecutionPlan, ExecutionResult, StepResult


def execute_plan(plan: ExecutionPlan, log_file=None) -> ExecutionResult:
    results = []

    for step in plan.steps:
        if log_file:
            append_log_event(
                log_file,
                "step_started",
                {
                    "step_id": step.step_id,
                    "action": step.action,
                    "params": step.params,
                    "description": step.description,
                },
            )

        try:
            action = registry.get(step.action)
            output = action(step.params)

            action_success = True
            if isinstance(output, dict) and "success" in output:
                action_success = bool(output["success"])

            if not action_success:
                step_result = StepResult(
                    step_id=step.step_id,
                    action=step.action,
                    success=False,
                    result=output,
                    error=(
                        output.get("stderr_preview")
                        or output.get("last_error")
                        or "Action returned success=False"
                    ),
                )
                results.append(step_result)

                if log_file:
                    append_log_event(
                        log_file,
                        "step_failed",
                        step_result.model_dump(),
                    )
                break

            step_result = StepResult(
                step_id=step.step_id,
                action=step.action,
                success=True,
                result=output,
            )
            results.append(step_result)

            if log_file:
                append_log_event(
                    log_file,
                    "step_finished",
                    step_result.model_dump(),
                )

        except Exception as e:
            step_result = StepResult(
                step_id=step.step_id,
                action=step.action,
                success=False,
                error=str(e),
            )
            results.append(step_result)

            if log_file:
                append_log_event(
                    log_file,
                    "step_failed",
                    step_result.model_dump(),
                )
            break

    overall_success = all(r.success for r in results)

    return ExecutionResult(
        goal=plan.goal,
        success=overall_success,
        steps_results=results,
    )
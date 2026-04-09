from app.domain.services.project_analyzer import analyze_project
from app.domain.services.context_builder import build_project_context
from app.infrastructure.logging.execution_logger import (
    append_log_event,
    create_execution_log_file,
)
from copilot_engine.loop import execute_plan_with_loop


def orchestrate(prompt: str, project_path: str):
    log_file = create_execution_log_file()

    append_log_event(
        log_file,
        "prompt_received",
        {
            "prompt": prompt,
            "project_path": project_path,
        },
    )

    # Execute the plan with the new engine
    execution_result = execute_plan_with_loop(prompt, project_path)

    append_log_event(
        log_file,
        "execution_completed",
        execution_result,
    )

    return {
        "goal": execution_result.get("plan", {}).get("goal", "Execute user request"),
        "reasoning": execution_result.get("plan", {}).get("reasoning", "Autonomous execution"),
        "intent": execution_result.get("intent"),
        "steps": execution_result.get("plan", {}).get("steps", []),
        "results": execution_result.get("results", []),
        "corrections": execution_result.get("corrections", 0),
        "status": execution_result.get("status", "unknown"),
        "log_file": str(log_file),
    }

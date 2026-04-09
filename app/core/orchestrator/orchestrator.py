from app.core.analysis.project_analyzer import analyze_project
from app.core.analysis.project_context_builder import build_project_context
from app.core.logging.execution_logger import (
    append_log_event,
    create_execution_log_file,
)
from app.core.orchestrator.executor import execute_plan
from app.core.orchestrator.plan_normalizer import normalize_plan
from app.core.orchestrator.plan_validator import validate_plan
from app.core.orchestrator.planner_llm import build_plan_with_llm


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

    project_profile = analyze_project(project_path)

    append_log_event(
        log_file,
        "project_profile_detected",
        project_profile.model_dump(),
    )

    project_context = build_project_context(project_path, project_profile)

    append_log_event(
        log_file,
        "project_context_built",
        project_context.model_dump(),
    )

    plan = build_plan_with_llm(
        prompt=prompt,
        project_path=project_path,
        project_profile=project_profile,
        project_context=project_context,
    )

    append_log_event(
        log_file,
        "plan_generated",
        plan.model_dump(),
    )

    normalized_plan = normalize_plan(plan, project_path)

    append_log_event(
        log_file,
        "plan_normalized",
        normalized_plan.model_dump(),
    )

    validated_plan = validate_plan(normalized_plan, project_path)

    append_log_event(
        log_file,
        "plan_validated",
        validated_plan.model_dump(),
    )

    result = execute_plan(validated_plan, log_file=log_file)

    append_log_event(
        log_file,
        "execution_finished",
        result.model_dump(),
    )

    return {
        "goal": validated_plan.goal,
        "reasoning": validated_plan.reasoning,
        "project_profile": project_profile.model_dump(),
        "project_context": project_context.model_dump(),
        "steps": [step.model_dump() for step in validated_plan.steps],
        "result": result.model_dump(),
        "log_file": str(log_file),
    }
from pathlib import Path
from typing import Any

# DEPRECATED - remove this generate_diff, truncate_diff
from app.infrastructure.utils.file_tools import read_file, write_file
from app.infrastructure.llm.router import choose_model
from app.infrastructure.llm.client import chat_with_model
from app.domain.services.context_builder import build_project_context
from app.infrastructure.actions.validation_actions import run_fastapi_validation_action


ALLOWED_REWRITE_MODES = {
    "full",
    "surgical",
    "create_related",
}

VALIDATION_ACTIONS = {
    "run_fastapi_validation": run_fastapi_validation_action,
}


def sanitize_model_output(content: str) -> str:
    cleaned = content.strip()

    if cleaned.startswith("```python"):
        cleaned = cleaned[len("```python") :].strip()
    elif cleaned.startswith("```"):
        cleaned = cleaned[len("```") :].strip()

    if cleaned.endswith("```"):
        cleaned = cleaned[:-3].strip()

    return cleaned


def _count_occurrences(content: str, token: str) -> int:
    return content.count(token)


def _read_related_file_contents(related_files: list[str]) -> dict[str, str]:
    related_contents: dict[str, str] = {}

    for related_file in related_files:
        try:
            related_contents[related_file] = read_file(related_file)
        except Exception:
            continue

    return related_contents


def detect_fastapi_prefix_duplication(
    original_content: str,
    new_content: str,
    related_contents: dict[str, str] | None = None,
) -> list[str]:
    warnings: list[str] = []
    related_contents = related_contents or {}

    project_has_router_prefix = any(
        "APIRouter(prefix=" in content for content in related_contents.values()
    )

    if project_has_router_prefix and "include_router(" in new_content and "prefix=" in new_content:
        warnings.append(
            "Possible FastAPI route prefix duplication detected. "
            "The rewrite added 'prefix=' in include_router(...) while related route files already use APIRouter(prefix=...)."
        )

    return warnings


def detect_duplicate_router_registration(
    original_content: str,
    new_content: str,
) -> list[str]:
    warnings: list[str] = []

    router_vars = [
        "health_router",
        "chat_router",
        "copilot_router",
        "orchestrator_router",
    ]

    for router_var in router_vars:
        old_count = _count_occurrences(original_content, f"include_router({router_var}")
        new_count = _count_occurrences(new_content, f"include_router({router_var}")

        if new_count > old_count + 1:
            warnings.append(
                f"Possible duplicated router registration detected for '{router_var}'."
            )

    return warnings


def detect_suspicious_config_duplication(
    original_content: str,
    new_content: str,
) -> list[str]:
    warnings: list[str] = []

    suspicious_tokens = [
        'tags=["copilot"]',
        "prefix=\"/copilot\"",
        "prefix='/copilot'",
        'prefix="/api"',
        "prefix='/api'",
    ]

    for token in suspicious_tokens:
        old_count = _count_occurrences(original_content, token)
        new_count = _count_occurrences(new_content, token)

        if new_count > old_count:
            warnings.append(
                f"Suspicious duplicated configuration detected: {token}"
            )

    return warnings


def detect_behavior_constraint_violations(
    original_content: str,
    new_content: str,
    behavior_constraints: list[str],
) -> list[str]:
    warnings: list[str] = []

    if not behavior_constraints:
        return warnings

    lowered_constraints = [constraint.lower() for constraint in behavior_constraints]

    if any("do not change route paths" in constraint for constraint in lowered_constraints):
        original_lines = [
            line.strip()
            for line in original_content.splitlines()
            if "include_router(" in line or "@router." in line
        ]
        new_lines = [
            line.strip()
            for line in new_content.splitlines()
            if "include_router(" in line or "@router." in line
        ]

        if set(original_lines) != set(new_lines):
            warnings.append(
                "Behavior constraint violation detected: route registration or route declaration changed."
            )

    if any("preserve existing api behavior" in constraint for constraint in lowered_constraints):
        if "include_router(" in original_content and "include_router(" in new_content:
            original_lines = [
                line.strip()
                for line in original_content.splitlines()
                if "include_router(" in line
            ]
            new_lines = [
                line.strip()
                for line in new_content.splitlines()
                if "include_router(" in line
            ]

            if set(original_lines) != set(new_lines):
                warnings.append(
                    "Behavior constraint violation detected: include_router semantics changed."
                )

    return warnings


def validate_rewrite(
    original_content: str,
    new_content: str,
    instruction: str,
    related_contents: dict[str, str] | None = None,
    behavior_constraints: list[str] | None = None,
) -> list[str]:
    warnings: list[str] = []
    related_contents = related_contents or {}
    behavior_constraints = behavior_constraints or []

    if not new_content.strip():
        warnings.append("Model returned empty content.")

    if len(original_content.strip()) > 0 and len(new_content.strip()) == 0:
        warnings.append("Original file had content, but rewritten file is empty.")

    instruction_lower = instruction.lower()
    original_lower = original_content.lower()
    new_lower = new_content.lower()

    must_preserve_tokens = [
        "choose_model",
        "default_model_by_task",
    ]

    for token in must_preserve_tokens:
        if token in original_lower and token not in new_lower:
            warnings.append(
                f"The rewritten file removed an important existing token: '{token}'."
            )

    suspicious_generic_tokens = [
        "task1",
        "task2",
        "model1",
        "model2",
        "modela",
        "modelb",
        "/path/to/project",
        "c:/path/to/project",
        "c:\\path\\to\\project",
    ]

    for token in suspicious_generic_tokens:
        if token in new_lower:
            warnings.append(
                f"The rewritten content contains suspicious generic placeholder token: '{token}'."
            )

    if len(original_content.strip()) > 0:
        original_len = len(original_content.strip())
        new_len = len(new_content.strip())

        if new_len < original_len * 0.3:
            warnings.append("Rewritten content is much shorter than the original file.")

        if new_len > original_len * 3:
            warnings.append("Rewritten content is much larger than the original file.")

    warnings.extend(
        detect_fastapi_prefix_duplication(
            original_content=original_content,
            new_content=new_content,
            related_contents=related_contents,
        )
    )
    warnings.extend(
        detect_duplicate_router_registration(
            original_content=original_content,
            new_content=new_content,
        )
    )
    warnings.extend(
        detect_suspicious_config_duplication(
            original_content=original_content,
            new_content=new_content,
        )
    )
    warnings.extend(
        detect_behavior_constraint_violations(
            original_content=original_content,
            new_content=new_content,
            behavior_constraints=behavior_constraints,
        )
    )

    if "sem mudar o comportamento" in instruction_lower or "without changing behavior" in instruction_lower:
        if original_content.strip() != new_content.strip():
            if "include_router(" in original_content and "include_router(" in new_content:
                original_lines = [
                    line.strip()
                    for line in original_content.splitlines()
                    if "include_router(" in line
                ]
                new_lines = [
                    line.strip()
                    for line in new_content.splitlines()
                    if "include_router(" in line
                ]

                if set(original_lines) != set(new_lines):
                    warnings.append(
                        "Router registration semantics changed while the instruction requested preserving behavior."
                    )

    deduped: list[str] = []
    seen = set()
    for warning in warnings:
        if warning not in seen:
            seen.add(warning)
            deduped.append(warning)

    return deduped


def build_rewrite_system_prompt(rewrite_mode: str) -> str:
    mode_guidance = {
        "surgical": (
            "- Apply only the minimal localized changes required.\n"
            "- Preserve structure, signatures, imports, and flow whenever possible.\n"
        ),
        "full": (
            "- You may restructure the whole file if truly necessary.\n"
            "- Even then, preserve existing behavior unless explicitly instructed otherwise.\n"
        ),
        "create_related": (
            "- Preserve current file behavior while adapting it to related changes.\n"
            "- Be careful with integration points and existing architecture conventions.\n"
        ),
    }[rewrite_mode]

    return (
        "You are editing an existing source code file.\n\n"
        "STRICT RULES:\n"
        "- Return ONLY the final full file content.\n"
        "- Do NOT use markdown code fences.\n"
        "- Do NOT explain anything.\n\n"
        "CRITICAL:\n"
        "- You MUST preserve the existing behavior of the file unless the instruction explicitly requires changing behavior.\n"
        "- You MUST base your changes on the CURRENT FILE CONTENT.\n"
        "- Do NOT invent placeholder values such as task1, task2, model1, model2.\n"
        "- Do NOT replace real project values with generic examples.\n"
        "- Do NOT remove existing functionality unless explicitly instructed.\n"
        "- If related files already contain route prefixes or configuration, do not duplicate them in another layer.\n\n"
        "EDITING MODE:\n"
        f"{mode_guidance}\n"
        "ARCHITECTURE RULES:\n"
        "- Reuse existing constants, imports, and logic whenever possible.\n"
        "- Keep the existing architecture style.\n"
        "- Preserve imports, route structure, and registration semantics unless explicitly required to change them.\n"
    )


def build_rewrite_prompt(
    project_path: str,
    file_path: str,
    instruction: str,
    original_content: str,
    project_context: str,
    related_contents: dict[str, str],
    behavior_constraints: list[str],
    rewrite_mode: str,
) -> str:
    related_sections: list[str] = []

    for related_file, related_content in related_contents.items():
        related_sections.append(
            f"RELATED FILE: {related_file}\n"
            f"CONTENT:\n{related_content[:6000]}\n"
        )

    related_files_block = "\n\n".join(related_sections) if related_sections else "No related files were provided."

    constraints_block = (
        "\n".join(f"- {constraint}" for constraint in behavior_constraints)
        if behavior_constraints
        else "- No explicit behavior constraints were provided."
    )

    return (
        f"PROJECT PATH:\n{project_path}\n\n"
        f"TARGET FILE:\n{file_path}\n\n"
        f"REWRITE MODE:\n{rewrite_mode}\n\n"
        f"USER INSTRUCTION:\n{instruction}\n\n"
        "BEHAVIOR CONSTRAINTS:\n"
        f"{constraints_block}\n\n"
        "IMPORTANT EDITING EXPECTATIONS:\n"
        "- Preserve the current behavior unless the user explicitly asked to change it.\n"
        "- Use the current file as the source of truth.\n"
        "- Do not duplicate route prefixes, tags, or router configuration that already exists elsewhere.\n"
        "- Do not invent fake mappings or placeholder values.\n"
        "- Keep the architecture consistent with the current project.\n\n"
        f"PROJECT CONTEXT:\n{project_context}\n\n"
        f"RELATED FILE CONTEXT:\n{related_files_block}\n\n"
        f"CURRENT FILE CONTENT:\n{original_content}\n"
    )


def build_fix_prompt(
    project_path: str,
    file_path: str,
    instruction: str,
    original_content: str,
    previous_candidate: str,
    project_context: str,
    related_contents: dict[str, str],
    behavior_constraints: list[str],
    rewrite_mode: str,
    semantic_warnings: list[str],
    validation_results: list[dict[str, Any]],
) -> str:
    validation_summary_lines: list[str] = []

    for result in validation_results:
        validation_summary_lines.append(
            f"- action={result.get('action')} success={result.get('success')} details={result.get('details')}"
        )

    validation_summary = (
        "\n".join(validation_summary_lines)
        if validation_summary_lines
        else "- No runtime validation results were collected."
    )

    warnings_block = (
        "\n".join(f"- {warning}" for warning in semantic_warnings)
        if semantic_warnings
        else "- No semantic warnings were collected."
    )

    related_sections: list[str] = []

    for related_file, related_content in related_contents.items():
        related_sections.append(
            f"RELATED FILE: {related_file}\n"
            f"CONTENT:\n{related_content[:4000]}\n"
        )

    related_files_block = "\n\n".join(related_sections) if related_sections else "No related files were provided."

    constraints_block = (
        "\n".join(f"- {constraint}" for constraint in behavior_constraints)
        if behavior_constraints
        else "- No explicit behavior constraints were provided."
    )

    return (
        f"PROJECT PATH:\n{project_path}\n\n"
        f"TARGET FILE:\n{file_path}\n\n"
        f"REWRITE MODE:\n{rewrite_mode}\n\n"
        f"ORIGINAL USER INSTRUCTION:\n{instruction}\n\n"
        "YOU MUST FIX THE PREVIOUS CANDIDATE.\n\n"
        "BEHAVIOR CONSTRAINTS:\n"
        f"{constraints_block}\n\n"
        "SEMANTIC WARNINGS FROM THE PREVIOUS CANDIDATE:\n"
        f"{warnings_block}\n\n"
        "VALIDATION RESULTS FROM THE PREVIOUS CANDIDATE:\n"
        f"{validation_summary}\n\n"
        f"PROJECT CONTEXT:\n{project_context}\n\n"
        f"RELATED FILE CONTEXT:\n{related_files_block}\n\n"
        f"ORIGINAL FILE CONTENT:\n{original_content}\n\n"
        f"PREVIOUS CANDIDATE CONTENT:\n{previous_candidate}\n\n"
        "Return a corrected full file content that resolves the warnings and validation issues while preserving behavior."
    )


def run_post_rewrite_validations(
    project_path: str,
    file_path: str,
    original_content: str,
    candidate_content: str,
    validation_actions: list[str],
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []

    if not validation_actions:
        return results

    target_path = Path(file_path).resolve()
    target_path.write_text(candidate_content, encoding="utf-8")

    try:
        for action_name in validation_actions:
            action_fn = VALIDATION_ACTIONS.get(action_name)

            if action_fn is None:
                results.append(
                    {
                        "action": action_name,
                        "success": False,
                        "details": "Validation action is not registered.",
                    }
                )
                continue

            try:
                output = action_fn({"project_path": project_path})
                success = bool(output.get("success", False))
                details = (
                    output.get("stderr_preview")
                    or output.get("stdout_preview")
                    or output.get("healthcheck", {})
                    or "Validation completed."
                )
                results.append(
                    {
                        "action": action_name,
                        "success": success,
                        "details": str(details)[:2000],
                        "output": output,
                    }
                )
            except Exception as exc:
                results.append(
                    {
                        "action": action_name,
                        "success": False,
                        "details": f"Validation raised exception: {exc}",
                    }
                )
    finally:
        target_path.write_text(original_content, encoding="utf-8")

    return results


def _all_validations_passed(results: list[dict[str, Any]]) -> bool:
    if not results:
        return True
    return all(bool(result.get("success")) for result in results)


def _build_used_files(
    build_context_used_files: list[str],
    related_files: list[str],
) -> list[str]:
    ordered: list[str] = []
    seen = set()

    for file_path in [*build_context_used_files, *related_files]:
        if file_path not in seen:
            seen.add(file_path)
            ordered.append(file_path)

    return ordered


def rewrite_file_action(params: dict) -> dict:
    project_path = params["project_path"]
    file_path = params["file_path"]
    instruction = params["instruction"]
    task_type = params.get("task_type", "edit")
    max_context_files = params.get("max_context_files", 5)
    rewrite_mode = params.get("rewrite_mode", "surgical")
    related_files = params.get("related_files", [])
    behavior_constraints = params.get("behavior_constraints", [])
    validation_actions = params.get("validation_actions", [])
    max_attempts = int(params.get("max_attempts", 1))
    requested_apply = params.get("apply", False)

    if rewrite_mode not in ALLOWED_REWRITE_MODES:
        raise ValueError(f"Invalid rewrite_mode: {rewrite_mode}")

    if max_attempts < 1:
        max_attempts = 1

    model = choose_model(task_type)

    original_content = read_file(file_path)

    build_context_used_files, project_context = build_project_context(
        project_path=project_path,
        prompt=instruction,
        target_file=file_path,
        max_files=max_context_files,
    )

    related_contents = _read_related_file_contents(related_files)
    used_files = _build_used_files(build_context_used_files, related_files)

    attempt_count = 0
    last_candidate = ""
    last_warnings: list[str] = []
    last_validation_results: list[dict[str, Any]] = []

    current_prompt = build_rewrite_prompt(
        project_path=project_path,
        file_path=file_path,
        instruction=instruction,
        original_content=original_content,
        project_context=project_context,
        related_contents=related_contents,
        behavior_constraints=behavior_constraints,
        rewrite_mode=rewrite_mode,
    )

    system_prompt = build_rewrite_system_prompt(rewrite_mode)

    while attempt_count < max_attempts:
        attempt_count += 1

        candidate_content = chat_with_model(
            model=model,
            prompt=current_prompt,
            system_prompt=system_prompt,
        )
        candidate_content = sanitize_model_output(candidate_content)

        if not candidate_content.strip():
            raise ValueError("Model returned empty content for file rewrite.")

        semantic_warnings = validate_rewrite(
            original_content=original_content,
            new_content=candidate_content,
            instruction=instruction,
            related_contents=related_contents,
            behavior_constraints=behavior_constraints,
        )

        validation_results = []
        if not semantic_warnings and validation_actions:
            validation_results = run_post_rewrite_validations(
                project_path=project_path,
                file_path=file_path,
                original_content=original_content,
                candidate_content=candidate_content,
                validation_actions=validation_actions,
            )

        last_candidate = candidate_content
        last_warnings = semantic_warnings
        last_validation_results = validation_results

        if not semantic_warnings and _all_validations_passed(validation_results):
            break

        if attempt_count >= max_attempts:
            break

        current_prompt = build_fix_prompt(
            project_path=project_path,
            file_path=file_path,
            instruction=instruction,
            original_content=original_content,
            previous_candidate=candidate_content,
            project_context=project_context,
            related_contents=related_contents,
            behavior_constraints=behavior_constraints,
            rewrite_mode=rewrite_mode,
            semantic_warnings=semantic_warnings,
            validation_results=validation_results,
        )

    diff = generate_diff(
        old_content=original_content,
        new_content=last_candidate,
        file_path=file_path,
    )
    diff = truncate_diff(diff)

    backup_path = None
    written = False
    blocked_by_safe_apply = False

    allow_apply = (
        requested_apply
        and not last_warnings
        and _all_validations_passed(last_validation_results)
    )

    if requested_apply and not allow_apply:
        blocked_by_safe_apply = True

    if allow_apply:
        result = write_file(
            file_path=file_path,
            content=last_candidate,
            create_backup=True,
        )
        backup_path = result["backup_path"]
        written = result["written"]

    preview = last_candidate[:500]

    return {
        "success": True,
        "model": model,
        "file_path": str(Path(file_path).resolve()),
        "backup_path": backup_path,
        "written": written,
        "requested_apply": requested_apply,
        "blocked_by_safe_apply": blocked_by_safe_apply,
        "rewrite_mode": rewrite_mode,
        "attempts": attempt_count,
        "used_files": used_files,
        "content_preview": preview,
        "diff": diff,
        "validation_warnings": last_warnings,
        "validation_results": last_validation_results,
    }
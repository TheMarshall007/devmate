import json
import re

from app.core.analysis.project_context_builder import ProjectContext
from app.core.analysis.project_profile import ProjectProfile
from app.core.model_router import choose_model
from app.core.ollama_client import chat_with_model
from app.core.orchestrator.models import ExecutionPlan, PlanStep


ALLOWED_ACTIONS = [
    "create_directory",
    "run_terminal",
    "diagnose_command",
    "rewrite_file",
    "run_fastapi_validation",
]


FORBIDDEN_PATH_PLACEHOLDERS = [
    "/path/to/project",
    "C:/path/to/project",
    "C:\\path\\to\\project",
    "<project_path>",
    "{project_path}",
]


def _strip_json_comments(text: str) -> str:
    return re.sub(r"^\s*//.*$", "", text, flags=re.MULTILINE)


def _extract_json_block(text: str) -> str:
    text = text.strip()

    if text.startswith("```json"):
        text = text[len("```json") :].strip()
    elif text.startswith("```"):
        text = text[len("```") :].strip()

    if text.endswith("```"):
        text = text[:-3].strip()

    return text


def build_plan_with_llm(
    prompt: str,
    project_path: str,
    project_profile: ProjectProfile,
    project_context: ProjectContext,
) -> ExecutionPlan:
    model = choose_model("chat")

    system_prompt = (
        "You are a software orchestration planner.\n"
        "Your job is to convert a natural language request into a JSON execution plan.\n\n"
        "STRICT RULES:\n"
        "- Return ONLY valid JSON.\n"
        "- Do NOT use markdown.\n"
        "- Do NOT explain anything outside JSON.\n"
        "- Do NOT include actions outside the allowed list.\n"
        "- Prefer the minimum safe number of steps.\n"
        "- Respect the detected architecture and conventions of the project.\n"
        "- Use the provided code context to infer the best implementation path.\n"
        "- Do not invent arbitrary architecture if the project already shows a pattern.\n\n"
        f"ALLOWED ACTIONS:\n{json.dumps(ALLOWED_ACTIONS, ensure_ascii=False)}\n\n"
        "ACTION GUIDELINES:\n"
        "- create_directory: use when the user asks to create folders/directories\n"
        "- rewrite_file: use when the user asks to change an existing file\n"
        "- run_terminal: use only for short-lived commands\n"
        "- diagnose_command: use when the user explicitly mentions an error/failure\n"
        "- run_fastapi_validation: use when the user wants to validate a FastAPI project\n\n"
        "CRITICAL ACTION RULES:\n"
        "- You may ONLY use actions from the allowed list.\n"
        "- You MUST NOT use any function names from the codebase as actions.\n"
        "- You MUST NOT invent intermediate helper steps.\n"
        "- You MUST NOT include steps like: extract_*, analyze_*, build_*, resolve_*.\n"
        "- These are internal functions and NOT executable actions.\n"
        "- If the user asks to modify a file, directly use rewrite_file.\n\n"
        "STRICT PARAMETER RULES:\n"
        "- create_directory requires: directory_path\n"
        "- rewrite_file requires: project_path, file_path, instruction\n"
        "- run_terminal requires: project_path, command\n"
        "- diagnose_command requires: project_path, command\n"
        "- run_fastapi_validation requires: project_path, module, host, port, health_path\n"
        "- NEVER use 'instructions' (plural), always use 'instruction'\n"
        "- file_path must be absolute whenever possible\n"
        "- project_path must always be included when relevant\n\n"
        "PATH RULES:\n"
        f"- NEVER use placeholder paths like: {json.dumps(FORBIDDEN_PATH_PLACEHOLDERS, ensure_ascii=False)}\n"
        f"- ALWAYS use the real project path provided by the user: {project_path}\n"
        "- If the target file is main.py, use the real absolute path built from the project path.\n\n"
        "CRITICAL PATH ENFORCEMENT:\n"
        "- You MUST ALWAYS use the exact project_path provided.\n"
        "- NEVER generate a different project_path.\n"
        "- If you do, the plan will be rejected.\n"
        "- The system WILL override your paths.\n\n"
        "STEP RULES:\n"
        "- Every step MUST include step_id.\n"
        "- step_id must start at 1 and increase by 1.\n"
        "- Never omit step_id.\n\n"
        "OUTPUT CONTRACT:\n"
        "- Return a JSON object with ONLY these top-level fields: goal, reasoning, steps.\n"
        "- Do NOT include project_profile.\n"
        "- Do NOT include project_context.\n"
        "- Do NOT include result.\n"
        "- Do NOT include log_file.\n"
        "- Do NOT include comments.\n"
        "- JSON does not support // comments.\n\n"
        "JSON FORMAT:\n"
        "{\n"
        '  "goal": "string",\n'
        '  "reasoning": "string",\n'
        '  "steps": [\n'
        "    {\n"
        '      "step_id": 1,\n'
        '      "action": "string",\n'
        '      "params": {},\n'
        '      "description": "string",\n'
        '      "requires_confirmation": false\n'
        "    }\n"
        "  ]\n"
        "}\n\n"
        "EXAMPLE:\n"
        "{"
        '  "goal": "Refactor main.py",'
        '  "reasoning": "The user asked to improve main.py safely.",'
        '  "steps": ['
        "    {"
        '      "step_id": 1,'
        '      "action": "rewrite_file",'
        '      "params": {'
        f'        "project_path": "{project_path}",'
        f'        "file_path": "{project_path}/main.py",'
        '        "instruction": "Refactor main.py without changing behavior.",'
        '        "apply": false'
        "      },"
        '      "description": "Generate a safe refactor proposal for main.py",'
        '      "requires_confirmation": false'
        "    }"
        "  ]"
        "}"
    )

    profile_json = json.dumps(project_profile.model_dump(), ensure_ascii=False, indent=2)
    context_json = json.dumps(project_context.model_dump(), ensure_ascii=False, indent=2)

    user_prompt = (
        f"PROJECT PATH:\n{project_path}\n\n"
        f"PROJECT PROFILE:\n{profile_json}\n\n"
        f"PROJECT CODE CONTEXT:\n{context_json}\n\n"
        f"USER REQUEST:\n{prompt}\n\n"
        "Generate the execution plan JSON now."
    )

    raw_response = chat_with_model(
        model=model,
        prompt=user_prompt,
        system_prompt=system_prompt,
    )

    try:
        json_text = _extract_json_block(raw_response)
        json_text = _strip_json_comments(json_text)
        data = json.loads(json_text)

        raw_steps = data.get("steps", [])
        if not isinstance(raw_steps, list):
            raise ValueError("'steps' must be a list")

        normalized_steps = []

        for index, step in enumerate(raw_steps, start=1):
            if not isinstance(step, dict):
                raise ValueError(f"Step at index {index} is not an object")

            step_id = step.get("step_id", step.get("step_number", index))
            action = step.get("action", step.get("action_type"))
            params = step.get("params", {})

            if not action:
                raise ValueError(f"Step at index {index} is missing 'action'")

            if not isinstance(params, dict):
                raise ValueError(f"Step at index {index} has invalid 'params'")

            if "instructions" in params and "instruction" not in params:
                params["instruction"] = params.pop("instructions")

            if "project_path" in params:
                params["project_path"] = project_path

            normalized_steps.append(
                PlanStep(
                    step_id=step_id,
                    action=action,
                    params=params,
                    description=step.get("description"),
                    requires_confirmation=step.get("requires_confirmation", False),
                )
            )

        return ExecutionPlan(
            goal=data.get("goal", prompt),
            reasoning=data.get("reasoning"),
            steps=normalized_steps,
        )

    except Exception as exc:
        raise ValueError(
            f"Failed to parse execution plan from LLM response. Raw response: {raw_response}"
        ) from exc
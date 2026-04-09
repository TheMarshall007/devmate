from app.core.terminal_tools import run_command
from app.core.file_tools import read_file
from app.core.log_tools import extract_file_candidates_from_log
from app.core.model_router import choose_model
from app.core.ollama_client import chat_with_model


def run_terminal_action(params: dict) -> dict:
    command = params["command"]
    project_path = params["project_path"]
    timeout_seconds = params.get("timeout_seconds", 60)
    allow_dangerous = params.get("allow_dangerous", False)

    return run_command(
        command=command,
        cwd=project_path,
        timeout_seconds=timeout_seconds,
        allow_dangerous=allow_dangerous,
    )


def diagnose_command_action(params: dict) -> dict:
    project_path = params["project_path"]
    command = params["command"]
    task_type = params.get("task_type", "diagnose")
    timeout_seconds = params.get("timeout_seconds", 60)
    max_context_files = params.get("max_context_files", 5)
    allow_dangerous = params.get("allow_dangerous", False)

    model = choose_model(task_type)

    command_result = run_command(
        command=command,
        cwd=project_path,
        timeout_seconds=timeout_seconds,
        allow_dangerous=allow_dangerous,
    )

    stdout = command_result["stdout"]
    stderr = command_result["stderr"]
    combined_log = f"{stdout}\n{stderr}".strip()

    used_files: list[str] = []
    extra_context_sections: list[str] = []

    if command_result["success"] and not stderr.strip():
        diagnosis = (
            "The command completed successfully. "
            "No error was detected in stderr, and the return code indicates success. "
            "There is no failure to diagnose for this execution."
        )

        return {
            "model": model,
            "command": command_result["command"],
            "cwd": command_result["cwd"],
            "returncode": command_result["returncode"],
            "success": command_result["success"],
            "blocked": command_result["blocked"],
            "block_reason": command_result["block_reason"],
            "stdout_preview": stdout[:2000],
            "stderr_preview": stderr[:2000],
            "used_files": [],
            "diagnosis": diagnosis,
        }

    file_candidates = extract_file_candidates_from_log(
        log_text=combined_log,
        project_path=project_path,
    )

    for file_path in file_candidates[:max_context_files]:
        try:
            content = read_file(file_path)
        except Exception:
            continue

        used_files.append(file_path)
        extra_context_sections.append(
            f"FILE: {file_path}\nCONTENT:\n{content[:6000]}\n"
        )

    if not used_files:
        extra_context_sections.append(
            f"NO DIRECT FILES WERE EXTRACTED FROM THE LOG.\n"
            f"PROJECT PATH: {project_path}\n"
        )

    diagnosis_prompt = (
        f"PROJECT PATH:\n{project_path}\n\n"
        f"COMMAND:\n{command}\n\n"
        f"RETURN CODE:\n{command_result['returncode']}\n\n"
        f"STDOUT:\n{stdout[:4000]}\n\n"
        f"STDERR:\n{stderr[:4000]}\n\n"
        f"RELATED FILE CONTEXT:\n{'\n\n'.join(extra_context_sections)}\n\n"
        "Please analyze this command result and answer:\n"
        "1. What is the most likely root cause?\n"
        "2. Which files seem most relevant?\n"
        "3. What should be changed next?\n"
        "Be practical and concise.\n"
        "If the command succeeded, explicitly say there is no error to diagnose.\n"
    )

    diagnosis = chat_with_model(
        model=model,
        prompt=diagnosis_prompt,
        system_prompt=(
            "You are a local software development copilot specialized in debugging build and runtime issues.\n"
            "Be precise, practical, and focused on root cause analysis.\n"
            "Do not invent failures when the command succeeded.\n"
        ),
    )

    return {
        "model": model,
        "command": command_result["command"],
        "cwd": command_result["cwd"],
        "returncode": command_result["returncode"],
        "success": command_result["success"],
        "blocked": command_result["blocked"],
        "block_reason": command_result["block_reason"],
        "stdout_preview": stdout[:2000],
        "stderr_preview": stderr[:2000],
        "used_files": used_files,
        "diagnosis": diagnosis,
    }
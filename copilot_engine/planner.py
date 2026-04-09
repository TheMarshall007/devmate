"""Planner

Generates execution plans for development tasks.
"""

import json
from typing import List

from app.infrastructure.llm.router import choose_model
from app.infrastructure.llm.client import chat_with_model
from app.domain.services.project_analyzer import analyze_project
from app.domain.services.context_builder import build_project_context
from app.domain.models.intent import ResolvedIntent


ALLOWED_ACTIONS = [
    "create_file",
    "edit_file",
    "run_command",
    "analyze_code",
    "validate_project",
]


def generate_plan(intent: ResolvedIntent, prompt: str, project_path: str) -> dict:
    """Generate an execution plan based on intent and context"""

    # Analyze project
    project_profile = analyze_project(project_path)

    # Build context
    used_files, context = build_project_context(project_path, prompt, max_files=10)

    # Choose model
    model = choose_model("planning")

    # System prompt
    system_prompt = f"""You are a software development planner. Convert user requests into executable plans.

ALLOWED ACTIONS: {json.dumps(ALLOWED_ACTIONS, ensure_ascii=False)}

ACTION DESCRIPTIONS:
- create_file: Create a new file with content
- edit_file: Modify an existing file
- run_command: Execute a terminal command
- analyze_code: Analyze code for issues
- validate_project: Validate project structure

JSON FORMAT:
{{
  "goal": "string",
  "reasoning": "string",
  "steps": [
    {{
      "step_id": 1,
      "action": "string",
      "params": {{}},
      "description": "string",
      "requires_confirmation": false
    }}
  ]
}}

Intent: {intent.intent}
Mode: {intent.mode}
"""

    user_prompt = f"""
PROJECT PATH: {project_path}
PROJECT PROFILE: {project_profile.model_dump()}
CONTEXT: {context}
USER REQUEST: {prompt}

Generate the execution plan JSON.
"""

    raw_response = chat_with_model(
        model=model,
        prompt=user_prompt,
        system_prompt=system_prompt,
    )

    # Extract JSON
    try:
        json_start = raw_response.find('{')
        json_end = raw_response.rfind('}') + 1
        json_text = raw_response[json_start:json_end]
        plan = json.loads(json_text)
        return plan
    except:
        # Fallback plan
        return {
            "goal": "Process user request",
            "reasoning": "Fallback plan due to parsing error",
            "steps": [
                {
                    "step_id": 1,
                    "action": "analyze_code",
                    "params": {"query": prompt},
                    "description": "Analyze the request",
                    "requires_confirmation": False
                }
            ]
        }

"""Execution Loop

Manages the execution loop with validation and correction.
"""

from typing import Dict, Any, List
import logging

from .intent_parser import parse_intent
from .planner import generate_plan
from .executor import execute_step
from .validator import validate_step

logger = logging.getLogger(__name__)


def execute_plan_with_loop(prompt: str, project_path: str, max_iterations: int = 3) -> Dict[str, Any]:
    """Execute a plan with validation and correction loop"""

    # Parse intent
    intent = parse_intent(prompt)
    logger.info(f"Parsed intent: {intent.intent} ({intent.mode})")

    # Generate plan
    plan = generate_plan(intent, prompt, project_path)
    logger.info(f"Generated plan with {len(plan.get('steps', []))} steps")

    results = []
    corrections = 0

    for step in plan.get("steps", []):
        step_id = step.get("step_id")
        action = step.get("action")
        params = step.get("params", {})
        description = step.get("description", "")

        logger.info(f"Executing step {step_id}: {action} - {description}")

        # Execute step
        result = execute_step(action, params, project_path)
        results.append({
            "step": step,
            "result": result
        })

        # Validate
        validation = validate_step(action, params, result, project_path)

        if not validation.get("valid", False):
            issues = validation.get("issues", [])
            logger.warning(f"Step {step_id} validation failed: {issues}")

            if corrections < max_iterations:
                # Attempt correction (simplified)
                corrections += 1
                logger.info(f"Attempting correction {corrections} for step {step_id}")
                # For now, just log; could implement correction logic
            else:
                logger.error(f"Max corrections reached for step {step_id}")
                break
        else:
            logger.info(f"Step {step_id} validated successfully")

    return {
        "intent": intent.model_dump(),
        "plan": plan,
        "results": results,
        "corrections": corrections,
        "status": "completed" if corrections < max_iterations else "failed"
    }

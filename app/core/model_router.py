from app.core.config import DEFAULT_MODEL_BY_TASK


def choose_model(task_type: str) -> str:
    return DEFAULT_MODEL_BY_TASK.get(task_type, DEFAULT_MODEL_BY_TASK["chat"])
"""LLM Model Router

Roteia o prompt para o modelo apropriado baseado na tarefa.
"""

from app.config import DEFAULT_MODEL_BY_TASK


def choose_model(task_type: str) -> str:
    """Escolhe o melhor modelo para a tarefa"""
    return DEFAULT_MODEL_BY_TASK.get(task_type, DEFAULT_MODEL_BY_TASK["chat"])

"""LLM Client Integration

Comunica com Ollama ou outro LLM local.
"""

import httpx
from app.config import OLLAMA_CHAT_ENDPOINT


def chat_with_model(model: str, prompt: str, system_prompt: str | None = None) -> str:
    """Envia um prompt para o modelo e retorna a resposta"""
    messages = []

    if system_prompt:
        messages.append({
            "role": "system",
            "content": system_prompt,
        })
    else:
        messages.append({
            "role": "system",
            "content": (
                "You are a local software development copilot. "
                "Be precise, practical, and code-focused."
            ),
        })

    messages.append({
        "role": "user",
        "content": prompt,
    })

    response = httpx.post(
        OLLAMA_CHAT_ENDPOINT,
        json={
            "model": model,
            "messages": messages,
            "stream": False,
        },
        timeout=180.0,
    )
    response.raise_for_status()
    data = response.json()
    return data["message"]["content"]

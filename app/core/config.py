OLLAMA_BASE_URL = "http://127.0.0.1:11434"
OLLAMA_CHAT_ENDPOINT = f"{OLLAMA_BASE_URL}/api/chat"

DEFAULT_MODEL_BY_TASK = {
    "quick": "qwen2.5-coder:7b",
    "chat": "qwen2.5-coder:14b",
    "edit": "qwen2.5-coder:14b",
    "review": "qwen2.5-coder:14b",
    "diagnose": "qwen2.5-coder:14b",
}
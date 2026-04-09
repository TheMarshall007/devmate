"""Configuration settings for Local Dev Copilot"""

# Ollama API endpoint
OLLAMA_CHAT_ENDPOINT = "http://localhost:11434/api/chat"

# Default models by task type
DEFAULT_MODEL_BY_TASK = {
    "chat": "mistral",
    "code": "codellama",
    "analysis": "mistral",
    "planning": "mistral",
    "diagnose": "mistral",
}

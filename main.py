from fastapi import FastAPI

from app.api.routes_chat import router as chat_router
from app.api.routes_copilot import router as copilot_router
from app.api.routes_health import router as health_router
from app.api.routes_orchestrator import router as orchestrator_router

app = FastAPI(title="Local Dev Copilot")

app.include_router(health_router)
app.include_router(chat_router)
app.include_router(copilot_router)
app.include_router(orchestrator_router)
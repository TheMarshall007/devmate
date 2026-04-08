from fastapi import FastAPI

from app.api.routes_chat import router as chat_router
from app.api.routes_copilot import router as copilot_router
from app.api.routes_edit import router as edit_router
from app.api.routes_health import router as health_router
from app.api.routes_project import router as project_router
from app.api.routes_terminal import router as terminal_router
from app.api.routes_diagnose import router as diagnose_router

app = FastAPI(title="Local Dev Copilot")

app.include_router(health_router)
app.include_router(chat_router)
app.include_router(project_router)
app.include_router(copilot_router)
app.include_router(edit_router)
app.include_router(terminal_router)
app.include_router(diagnose_router)
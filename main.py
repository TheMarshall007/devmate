from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Temporary: Import from old location until full migration is complete
# TODO: Update to new structure after all routes are migrated
from app.api.routes_chat import router as chat_router
from app.api.routes_copilot import router as copilot_router
from app.api.routes_orchestrator import router as orchestrator_router

# New chat endpoints with persistent sessions
from app.api.v1.chat import router as chat_v1_router

app = FastAPI(title="Local Dev Copilot")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include routers
app.include_router(chat_router)
app.include_router(copilot_router)
app.include_router(orchestrator_router)

# Include new v1 chat router
app.include_router(chat_v1_router)

# Note: /health endpoint removed - not essential for GitHub Copilot alignment

@app.get("/")
async def read_root():
    """Serve the chat interface"""
    return FileResponse("chat.html", media_type="text/html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

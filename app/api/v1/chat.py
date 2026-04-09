"""Chat API Endpoints

Endpoints for persistent chat sessions with conversation history.
"""

from fastapi import APIRouter, HTTPException
import logging

from app.domain.services.session_manager import session_manager
from app.domain.models.session import (
    CreateSessionRequest,
    CreateSessionResponse,
    SendMessageRequest,
    SendMessageResponse,
    GetHistoryRequest,
    GetHistoryResponse,
)
from app.infrastructure.llm.router import choose_model
from app.infrastructure.llm.client import chat_with_model
from app.domain.services.context_builder import build_project_context

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/session", response_model=CreateSessionResponse)
def create_session(request: CreateSessionRequest) -> CreateSessionResponse:
    """Create a new chat session"""
    try:
        logger.info(f"Creating session: user_id='{request.user_id}', project_path='{request.project_path}'")
        response = session_manager.create_session(request)
        logger.info(f"Session created: {response.session_id}")
        return response
    except Exception as exc:
        logger.error(f"Error creating session: {str(exc)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/message", response_model=SendMessageResponse)
def send_message(request: SendMessageRequest) -> SendMessageResponse:
    """Send a message to a chat session and get AI response"""
    try:
        logger.info(f"Send message: session_id='{request.session_id}', task_type='{request.task_type}', message length={len(request.message)}")
        # Get the session to build context
        session = session_manager.get_session(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail=f"Session {request.session_id} not found")

        # Build conversation context from history
        messages = []
        for msg in session.messages[-10:]:  # Last 10 messages for context
            messages.append({
                "role": msg.role,
                "content": msg.content,
            })

        # Add the new user message
        messages.append({
            "role": "user",
            "content": request.message,
        })

        # Choose model and get response
        model = choose_model(request.task_type)

        # Build project context
        used_files, context = build_project_context(
            project_path=session.project_path,
            prompt=request.message,
            max_files=10,
        )

        # Create full prompt with project context
        full_prompt = (
            f"You are a local software development copilot working on project: {session.project_path}. "
            "Use the project context below to answer the user's request. "
            "Be practical, specific, and reference the provided files when relevant. "
            "Maintain conversation context. "
            "Respond in Portuguese (pt-BR).\n\n"
            f"USER REQUEST:\n{request.message}\n\n"
            f"PROJECT CONTEXT:\n{context}\n"
        )

        # Get AI response
        ai_response_content = chat_with_model(
            model=model,
            prompt=full_prompt,
        )

        # Update session with new messages
        from app.domain.models.session import Message
        from datetime import datetime

        user_message = Message(
            role="user",
            content=request.message,
            timestamp=datetime.now(),
        )
        assistant_message = Message(
            role="assistant",
            content=ai_response_content,
            timestamp=datetime.now(),
        )

        session.messages.append(user_message)
        session.messages.append(assistant_message)

        # Save session
        session_manager._save_session(session)

        logger.info(f"Message sent: model='{model}', response length={len(ai_response_content)}")
        return SendMessageResponse(
            session_id=session.session_id,
            message=user_message,
            assistant_response=assistant_message,
            model_used=model,
        )

    except ValueError as exc:
        logger.error(f"ValueError in send_message: {str(exc)}")
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        logger.error(f"Error in send_message: {str(exc)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/history", response_model=GetHistoryResponse)
def get_history(request: GetHistoryRequest) -> GetHistoryResponse:
    """Get the message history for a chat session"""
    try:
        return session_manager.get_history(request)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/sessions")
def list_sessions(user_id: str):
    """List all sessions for a user"""
    try:
        sessions = session_manager.list_sessions(user_id)
        return {
            "user_id": user_id,
            "sessions": [
                {
                    "session_id": s.session_id,
                    "project_path": s.project_path,
                    "created_at": s.created_at,
                    "message_count": len(s.messages),
                }
                for s in sessions
            ]
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


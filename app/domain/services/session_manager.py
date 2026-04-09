"""Session Manager Service

Manages conversation sessions with persistent chat history.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from uuid import uuid4

from app.domain.models.session import (
    ConversationSession,
    Message,
    CreateSessionRequest,
    CreateSessionResponse,
    SendMessageRequest,
    SendMessageResponse,
    GetHistoryRequest,
    GetHistoryResponse,
)


class SessionManager:
    """Manages conversation sessions stored in JSON files"""

    def __init__(self, storage_path: str = "sessions"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(exist_ok=True)
        self._sessions: Dict[str, ConversationSession] = {}
        self._load_all_sessions()

    def _get_session_file(self, session_id: str) -> Path:
        """Get the file path for a session"""
        return self.storage_path / f"{session_id}.json"

    def _load_all_sessions(self):
        """Load all sessions from disk"""
        for session_file in self.storage_path.glob("*.json"):
            try:
                with open(session_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    session = ConversationSession(**data)
                    self._sessions[session.session_id] = session
            except Exception:
                # Skip corrupted files
                continue

    def _save_session(self, session: ConversationSession):
        """Save a session to disk"""
        session.updated_at = datetime.now()
        session_file = self._get_session_file(session.session_id)
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(session.model_dump(), f, default=str, indent=2)

    def create_session(self, request: CreateSessionRequest) -> CreateSessionResponse:
        """Create a new conversation session"""
        session = ConversationSession(
            user_id=request.user_id,
            project_path=request.project_path,
        )
        self._sessions[session.session_id] = session
        self._save_session(session)
        return CreateSessionResponse(
            session_id=session.session_id,
            created_at=session.created_at,
        )

    def get_session(self, session_id: str) -> Optional[ConversationSession]:
        """Get a session by ID"""
        return self._sessions.get(session_id)

    def send_message(self, request: SendMessageRequest) -> SendMessageResponse:
        """Send a message to a session and get AI response"""
        session = self.get_session(request.session_id)
        if not session:
            raise ValueError(f"Session {request.session_id} not found")

        # Add user message
        user_message = Message(
            role="user",
            content=request.message,
        )
        session.messages.append(user_message)

        # Generate AI response (this will be implemented with LLM)
        # For now, return a placeholder
        assistant_response = Message(
            role="assistant",
            content="This is a placeholder response. LLM integration coming soon.",
        )
        session.messages.append(assistant_response)

        self._save_session(session)

        return SendMessageResponse(
            session_id=session.session_id,
            message=user_message,
            assistant_response=assistant_response,
            model_used="placeholder-model",
        )

    def get_history(self, request: GetHistoryRequest) -> GetHistoryResponse:
        """Get the message history for a session"""
        session = self.get_session(request.session_id)
        if not session:
            raise ValueError(f"Session {request.session_id} not found")

        return GetHistoryResponse(
            session_id=session.session_id,
            messages=session.messages,
            project_path=session.project_path,
        )

    def list_sessions(self, user_id: str) -> List[ConversationSession]:
        """List all sessions for a user"""
        return [s for s in self._sessions.values() if s.user_id == user_id]


# Global session manager instance
session_manager = SessionManager()

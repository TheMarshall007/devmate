"""Session Management Models

Models for managing conversation sessions with persistent chat history.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from uuid import uuid4


class Message(BaseModel):
    """A single message in a conversation"""
    role: str = Field(..., description="Role of the message sender (user, assistant, system)")
    content: str = Field(..., description="Content of the message")
    timestamp: datetime = Field(default_factory=datetime.now)


class ConversationSession(BaseModel):
    """A conversation session with persistent history"""
    session_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique session identifier")
    user_id: str = Field(..., description="User identifier")
    messages: List[Message] = Field(default_factory=list, description="Conversation history")
    project_path: str = Field(..., description="Path to the project being worked on")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class CreateSessionRequest(BaseModel):
    """Request to create a new session"""
    user_id: str = Field(..., description="User identifier")
    project_path: str = Field(..., description="Path to the project")


class CreateSessionResponse(BaseModel):
    """Response when creating a session"""
    session_id: str
    created_at: datetime


class SendMessageRequest(BaseModel):
    """Request to send a message in a session"""
    session_id: str = Field(..., description="Session to send message to")
    message: str = Field(..., min_length=1, description="Message content")
    task_type: str = Field(default="chat", description="Type of task for model selection")


class SendMessageResponse(BaseModel):
    """Response when sending a message"""
    session_id: str
    message: Message
    assistant_response: Message
    model_used: str


class GetHistoryRequest(BaseModel):
    """Request to get session history"""
    session_id: str = Field(..., description="Session to get history for")


class GetHistoryResponse(BaseModel):
    """Response with session history"""
    session_id: str
    messages: List[Message]
    project_path: str

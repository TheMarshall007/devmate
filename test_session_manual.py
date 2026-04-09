#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from app.domain.services.session_manager import session_manager
from app.domain.models.session import CreateSessionRequest

# Test session creation
request = CreateSessionRequest(
    user_id="test_user_manual",
    project_path="C:/dev/PythonProject/local-dev-copilot"
)

try:
    response = session_manager.create_session(request)
    print("Session created successfully:")
    print(f"Session ID: {response.session_id}")
    print(f"Created at: {response.created_at}")

    # Test getting the session
    session = session_manager.get_session(response.session_id)
    if session:
        print("Session retrieved successfully:")
        print(f"User ID: {session.user_id}")
        print(f"Project path: {session.project_path}")
        print(f"Message count: {len(session.messages)}")
    else:
        print("Failed to retrieve session")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()

"""Intent Parser

Parses user intent from natural language prompts.
"""

from app.domain.services.intent_resolver import resolve_intent
from app.domain.models.intent import ResolvedIntent


def parse_intent(prompt: str) -> ResolvedIntent:
    """Parse user intent from prompt"""
    return resolve_intent(prompt)

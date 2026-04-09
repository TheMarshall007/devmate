from typing import Literal
from pydantic import BaseModel


IntentType = Literal[
    "advisor",
    "explain",
    "edit_existing",
    "create_feature",
    "bugfix",
    "refactor",
    "diagnose",
]


ExecutionMode = Literal["advisor", "builder"]


class ResolvedIntent(BaseModel):
    """Intenção do usuário resolvida e classificada"""
    mode: ExecutionMode
    intent: IntentType
    reasoning: str


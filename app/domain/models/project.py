from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class ProjectProfile(BaseModel):
    """Perfil detectado de um projeto"""
    project_path: str
    language: Optional[str] = None
    framework: Optional[str] = None
    architecture_style: Optional[str] = None
    source_root: Optional[str] = None
    detected_files: List[str] = Field(default_factory=list)
    detected_directories: List[str] = Field(default_factory=list)
    conventions: Dict[str, Optional[str]] = Field(default_factory=dict)
    reasoning: List[str] = Field(default_factory=list)


class ProjectContext(BaseModel):
    """Contexto extraído de um projeto para análise"""
    project_path: str
    project_profile: ProjectProfile
    relevant_files: List[str] = Field(default_factory=list)
    context_text: str = ""


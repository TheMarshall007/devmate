from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PlanStep(BaseModel):
    step_id: int = Field(..., description="Ordem do passo no plano")
    action: str = Field(..., description="Nome da ação registrada")
    params: Dict[str, Any] = Field(default_factory=dict)

    requires_confirmation: bool = False
    description: Optional[str] = None


class ExecutionPlan(BaseModel):
    goal: str = Field(..., description="Objetivo geral do plano")
    steps: List[PlanStep] = Field(default_factory=list)

    reasoning: Optional[str] = None
    requires_confirmation: bool = False


class StepResult(BaseModel):
    step_id: int
    action: str
    success: bool

    result: Optional[Any] = None
    error: Optional[str] = None


class ExecutionResult(BaseModel):
    goal: str
    success: bool

    steps_results: List[StepResult] = Field(default_factory=list)
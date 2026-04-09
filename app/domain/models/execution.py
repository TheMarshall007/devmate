from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ExecutionPlan(BaseModel):
    """Plano estruturado de execução"""
    goal: str = Field(..., description="Objetivo geral do plano")
    steps: List["PlanStep"] = Field(default_factory=list)
    reasoning: Optional[str] = None
    requires_confirmation: bool = False


class PlanStep(BaseModel):
    """Um passo individual no plano de execução"""
    step_id: int = Field(..., description="Ordem do passo no plano")
    action: str = Field(..., description="Nome da ação registrada")
    params: Dict[str, Any] = Field(default_factory=dict)
    requires_confirmation: bool = False
    description: Optional[str] = None


class StepResult(BaseModel):
    """Resultado da execução de um passo"""
    step_id: int
    action: str
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None


class ExecutionResult(BaseModel):
    """Resultado final da execução de um plano"""
    goal: str
    success: bool
    steps_results: List[StepResult] = Field(default_factory=list)


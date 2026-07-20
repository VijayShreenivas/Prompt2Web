from pydantic import BaseModel
from typing import List, Optional
from app.schemas.validation import ValidationErrorSchema

class RepairStep(BaseModel):
    error_code: str
    target_file: str
    affected_symbol: str
    action: str
    description: str
    priority: int

class RepairPlan(BaseModel):
    repairable_errors: List[ValidationErrorSchema]
    non_repairable_errors: List[ValidationErrorSchema]
    repair_steps: List[RepairStep]
    priority_order: List[str]
    estimated_iterations: int
    requires_ai: bool
    summary: str

class RepairResult(BaseModel):
    success: bool
    iterations: int
    fixed_errors: List[str]
    remaining_errors: List[str]
    repair_duration_ms: int
    strategies_used: List[str]
    summary: str

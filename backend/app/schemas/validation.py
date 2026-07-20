from pydantic import BaseModel
from typing import List, Optional

class ValidationErrorSchema(BaseModel):
    code: str
    category: str
    file: str
    message: str
    severity: str  # "error" or "warning"
    line: Optional[int] = None
    repairable: bool = False
    suggested_fix: str

class ValidationResultSchema(BaseModel):
    success: bool
    errors: List[ValidationErrorSchema]
    warnings: List[ValidationErrorSchema]
    project_type: str
    checked_files: List[str]
    summary: str
    error_count: int
    warning_count: int
    validators_run: List[str]
    duration_ms: int

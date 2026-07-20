"""Pydantic schemas for request/response contracts."""
from __future__ import annotations

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ProjectType(str, Enum):
    HTML = "html"
    REACT = "react"
    LANDING = "landing"
    DASHBOARD = "dashboard"
    PORTFOLIO = "portfolio"
    MULTI_PAGE = "multi_page"


class ProjectStatus(str, Enum):
    PENDING = "pending"
    GENERATING = "generating"
    COMPLETE = "complete"
    FAILED = "failed"


# ---------------------------------------------------------------------------
# Shared sub-models
# ---------------------------------------------------------------------------

class FileItem(BaseModel):
    """A single generated file in the project."""
    path: str = Field(..., description="Relative path within the project, e.g. 'src/index.html'")
    content: str = Field(..., description="Full file content as a UTF-8 string")
    language: Optional[str] = Field(None, description="Language hint for the editor (html, css, js, tsx, …)")


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=10, max_length=4000, description="Natural-language description of the desired website")
    project_type: ProjectType = Field(ProjectType.HTML, description="Target framework/type")
    provider: Optional[str] = Field(None, description="Optional AI provider name")
    style_preferences: Optional[dict] = Field(None, description="Optional style hints (colors, fonts, etc.)")
    reference_url: Optional[str] = Field(None, description="Optional URL to use as a visual reference")

    model_config = {"json_schema_extra": {
        "example": {
            "prompt": "Build a modern SaaS landing page for a project-management tool called Taskify.",
            "project_type": "landing",
        }
    }}


class EditRequest(BaseModel):
    project_id: str = Field(..., description="ID of the project to edit")
    instruction: str = Field(..., min_length=5, max_length=2000, description="Editing instruction in natural language")
    file_path: Optional[str] = Field(None, description="Scope the edit to a specific file")
    provider: Optional[str] = Field(None, description="Optional AI provider name")


from typing import List, Optional
from app.schemas.validation import ValidationResultSchema
# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------

class ProjectResponse(BaseModel):
    """Complete structured project returned by the API."""
    id: str
    status: ProjectStatus
    project_type: ProjectType
    framework: str
    prompt: str
    files: List[FileItem]
    file_count: int
    created_at: str
    message: Optional[str] = None
    validation: Optional[ValidationResultSchema] = None


class GenerateResponse(BaseModel):
    success: bool
    project: ProjectResponse
    generation_time_ms: int


class EditResponse(BaseModel):
    success: bool
    project: ProjectResponse
    changes_summary: str


class DownloadResponse(BaseModel):
    download_url: str
    expires_at: str


class HealthResponse(BaseModel):
    status: str
    version: str

"""
Internal domain models (not exposed directly via API).
These are the core data structures used throughout the business logic layer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.schemas.validation import ValidationResultSchema


@dataclass
class ProjectFile:
    """Represents a single file within a generated project."""
    path: str
    content: str
    language: Optional[str] = None


@dataclass
class ProjectObject:
    """
    Core domain object representing a fully generated project.
    This is what flows between the provider, parser, builder, and API layers.
    """
    id: str
    project_type: str
    framework: str
    prompt: str
    files: List[ProjectFile] = field(default_factory=list)
    status: str = "complete"
    created_at: datetime = field(default_factory=datetime.utcnow)
    metadata: dict = field(default_factory=dict)
    validation: Optional[ValidationResultSchema] = None

    @property
    def file_count(self) -> int:
        return len(self.files)

    def get_file(self, path: str) -> Optional[ProjectFile]:
        """Retrieve a file by its relative path."""
        return next((f for f in self.files if f.path == path), None)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "project_type": self.project_type,
            "framework": self.framework,
            "prompt": self.prompt,
            "files": [
                {"path": f.path, "content": f.content, "language": f.language}
                for f in self.files
            ],
            "file_count": self.file_count,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "metadata": self.metadata,
            "validation": self.validation.model_dump() if self.validation else None,
        }

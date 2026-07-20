from abc import ABC, abstractmethod
from typing import List, Tuple
from app.models.project import ProjectObject
from app.services.validation.models import ValidationError

class BaseValidator(ABC):
    """Base interface for all project source file validation plugins."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Returns unique validator name identifier."""
        pass

    @abstractmethod
    def validate(self, project: ProjectObject) -> Tuple[List[ValidationError], List[ValidationError]]:
        """
        Runs validation checks on the project files.
        Returns:
            Tuple of (errors, warnings)
        """
        pass

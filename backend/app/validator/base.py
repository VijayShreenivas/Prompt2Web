"""Abstract validator interface."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List


@dataclass
class ValidationResult:
    valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class BaseValidator(ABC):
    """Interface for all code validators."""

    @abstractmethod
    def validate(self, content: str) -> ValidationResult:
        """Validate source code and return a structured result."""
        ...

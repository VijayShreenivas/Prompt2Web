from typing import List
from app.services.validation.base import BaseValidator

class ValidatorRegistry:
    """Manages active validator plugins dynamically."""

    def __init__(self) -> None:
        self._validators: List[BaseValidator] = []

    def register(self, validator: BaseValidator) -> None:
        # Prevent duplicate validator registrations by name
        if not any(v.name == validator.name for v in self._validators):
            self._validators.append(validator)

    def get_validators(self) -> List[BaseValidator]:
        return self._validators

validator_registry = ValidatorRegistry()

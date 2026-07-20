from app.services.validation.models import ValidationError, ValidationResult
from app.services.validation.base import BaseValidator
from app.services.validation.registry import validator_registry, ValidatorRegistry
from app.services.validation.service import validation_service, ValidationService

# Import concrete validators to register them
from app.services.validation.dep_validator import DependencyValidator
from app.services.validation.react_validator import ReactValidator
from app.services.validation.ts_validator import TypeScriptValidator
from app.services.validation.html_validator import HTMLValidator
from app.services.validation.css_validator import CSSValidator
from app.services.validation.routing_validator import RoutingValidator

# Auto-register all validators by default in the registry
validator_registry.register(DependencyValidator())
validator_registry.register(ReactValidator())
validator_registry.register(TypeScriptValidator())
validator_registry.register(HTMLValidator())
validator_registry.register(CSSValidator())
validator_registry.register(RoutingValidator())

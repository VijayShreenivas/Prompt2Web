import time
import logging
from typing import List
from app.models.project import ProjectObject
from app.services.validation.registry import validator_registry
from app.services.validation.models import ValidationResult, ValidationError

logger = logging.getLogger("prompt2web.validation.service")

class ValidationService:
    """Orchestrates modular file validators and aggregates project validation results."""

    def validate(self, project: ProjectObject) -> ValidationResult:
        start_time = time.perf_counter()
        logger.info(f"Starting validation for project ID: {project.id} | type: {project.project_type}")

        all_errors: List[ValidationError] = []
        all_warnings: List[ValidationError] = []
        validators_run: List[str] = []

        # Run each registered validator
        for validator in validator_registry.get_validators():
            try:
                validators_run.append(validator.name)
                val_errors, val_warnings = validator.validate(project)
                all_errors.extend(val_errors)
                all_warnings.extend(val_warnings)
                logger.debug(f"Validator '{validator.name}' finished. Errors: {len(val_errors)}, Warnings: {len(val_warnings)}")
            except Exception as e:
                logger.exception(f"Validator '{validator.name}' failed with exception")
                # Wrap validator crashes as critical errors
                all_errors.append(ValidationError(
                    code=f"ERR_VALIDATOR_CRASH_{validator.name.upper()}",
                    category="system",
                    file="None",
                    message=f"Validator '{validator.name}' crashed internally: {str(e)}",
                    severity="error",
                    repairable=False,
                    suggested_fix="Inspect backend validator implementation and logs."
                ))

        duration_ms = int((time.perf_counter() - start_time) * 1000)
        checked_files = [f.path for f in project.files]
        success = len(all_errors) == 0

        # Construct summaries
        if success:
            summary = f"Validation passed successfully in {duration_ms}ms."
            if all_warnings:
                summary += f" Found {len(all_warnings)} warning(s)."
        else:
            summary = f"Validation failed with {len(all_errors)} error(s) and {len(all_warnings)} warning(s) in {duration_ms}ms."

        logger.info(f"Validation finished. Success: {success} | Errors: {len(all_errors)} | Warnings: {len(all_warnings)} | time: {duration_ms}ms")

        return ValidationResult(
            success=success,
            errors=all_errors,
            warnings=all_warnings,
            project_type=project.project_type,
            checked_files=checked_files,
            summary=summary,
            error_count=len(all_errors),
            warning_count=len(all_warnings),
            validators_run=validators_run,
            duration_ms=duration_ms
        )

validation_service = ValidationService()

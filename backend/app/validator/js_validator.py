"""
JS Validator stub.
Future: integrate with ESLint via subprocess or a dedicated linting service.
"""
import re
from app.validator.base import BaseValidator, ValidationResult


class JSValidator(BaseValidator):
    """Basic JavaScript/TypeScript validation — production linting integration pending."""

    def validate(self, content: str) -> ValidationResult:
        errors, warnings = [], []

        # Detect obvious syntax issues
        if content.count("{") != content.count("}"):
            warnings.append("Mismatched curly braces detected.")

        if content.count("(") != content.count(")"):
            warnings.append("Mismatched parentheses detected.")

        # Flag common anti-patterns
        if "eval(" in content:
            warnings.append("Use of eval() detected — potential security risk.")

        if "document.write(" in content:
            warnings.append("Use of document.write() is deprecated.")

        # Check for console.log in production (warning only)
        console_count = len(re.findall(r"console\.log\(", content))
        if console_count > 5:
            warnings.append(f"{console_count} console.log() statements found — remove before production.")

        return ValidationResult(valid=len(errors) == 0, errors=errors, warnings=warnings)

"""
HTML Validator stub.
Future: integrate with html5validator or W3C Markup Validation API.
"""
import re
from app.validator.base import BaseValidator, ValidationResult


class HTMLValidator(BaseValidator):
    """Basic structural HTML validation — production-ready integration pending."""

    def validate(self, content: str) -> ValidationResult:
        errors, warnings = [], []

        if "<!DOCTYPE html>" not in content.lower() and "<!doctype html>" not in content.lower():
            warnings.append("Missing <!DOCTYPE html> declaration.")

        if "<html" not in content.lower():
            errors.append("Missing <html> root element.")

        if "<title>" not in content.lower():
            warnings.append("Missing <title> element in <head>.")

        # Check for unclosed common tags (simple heuristic)
        for tag in ["div", "section", "main", "header", "footer", "nav"]:
            opens = len(re.findall(rf"<{tag}[\s>]", content, re.IGNORECASE))
            closes = len(re.findall(rf"</{tag}>", content, re.IGNORECASE))
            if opens != closes:
                warnings.append(f"Possibly unbalanced <{tag}> tags (open={opens}, close={closes}).")

        return ValidationResult(valid=len(errors) == 0, errors=errors, warnings=warnings)

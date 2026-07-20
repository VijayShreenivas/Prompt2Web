from typing import List, Tuple
from app.models.project import ProjectObject
from app.services.validation.base import BaseValidator
from app.services.validation.models import ValidationError

class CSSValidator(BaseValidator):
    @property
    def name(self) -> str:
        return "css_validator"

    def validate(self, project: ProjectObject) -> Tuple[List[ValidationError], List[ValidationError]]:
        errors: List[ValidationError] = []
        warnings: List[ValidationError] = []

        is_npm_project = any(f.path.endswith((".tsx", ".jsx", "tsconfig.json", "vite.config.ts")) for f in project.files)
        is_react = project.project_type in ("react", "dashboard") or is_npm_project

        # ── Check 1: Tailwind CSS Directives check ────────────────────
        # For React projects, find index.css or app.css
        css_file = next((f for f in project.files if f.path.endswith((".css", "index.css"))), None)
        
        if is_react:
            # If Tailwind config is missing, flag as warning
            has_tailwind_config = any("tailwind.config" in f.path for f in project.files)
            if not has_tailwind_config:
                warnings.append(ValidationError(
                    code="ERR_CSS_INVALID_TAILWIND",
                    category="css",
                    file="tailwind.config.js",
                    message="Tailwind CSS configuration file 'tailwind.config.js' is missing in React project.",
                    severity="warning",
                    repairable=True,
                    suggested_fix="Create a default tailwind.config.js file with correct content paths."
                ))

            if css_file:
                content = css_file.content
                directives = ["@tailwind base", "@tailwind components", "@tailwind utilities"]
                missing = [d for d in directives if d not in content]
                
                if missing:
                    warnings.append(ValidationError(
                        code="ERR_CSS_INVALID_TAILWIND",
                        category="css",
                        file=css_file.path,
                        message=f"Tailwind CSS Warning: Missing base directives in stylesheet: {', '.join(missing)}.",
                        severity="warning",
                        repairable=True,
                        suggested_fix=f"Inject Tailwind directives {directives} at the top of '{css_file.path}'."
                    ))

        return errors, warnings

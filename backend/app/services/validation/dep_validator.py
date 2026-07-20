import re
import json
import logging
from typing import List, Tuple, Set
from app.models.project import ProjectObject
from app.services.validation.base import BaseValidator
from app.services.validation.models import ValidationError

logger = logging.getLogger("prompt2web.validation.dep")

# Exclude common meta/build tools from unused warnings
EXCLUDED_FROM_UNUSED = {
    "react", "react-dom", "vite", "typescript", "postcss", "tailwindcss",
    "autoprefixer", "@vitejs/plugin-react", "postcss.config", "tailwind.config",
    "eslint", "prettier"
}

class DependencyValidator(BaseValidator):
    @property
    def name(self) -> str:
        return "dependency_validator"

    def validate(self, project: ProjectObject) -> Tuple[List[ValidationError], List[ValidationError]]:
        errors: List[ValidationError] = []
        warnings: List[ValidationError] = []

        # Find package.json
        pkg_file = next((f for f in project.files if f.path == "package.json"), None)
        if not pkg_file:
            is_npm_project = any(f.path.endswith((".tsx", ".jsx", "tsconfig.json", "vite.config.ts")) for f in project.files)
            if is_npm_project or project.project_type in ("react", "dashboard"):
                errors.append(ValidationError(
                    code="ERR_DEP_PACKAGE_JSON_MISSING",
                    category="dependency",
                    file="package.json",
                    message="package.json is missing from the project files.",
                    severity="error",
                    repairable=True,
                    suggested_fix="Generate a standard package.json file for the project framework."
                ))
            return errors, warnings

        # Parse package.json
        try:
            pkg_data = json.loads(pkg_file.content)
        except json.JSONDecodeError as e:
            errors.append(ValidationError(
                code="ERR_DEP_PACKAGE_JSON_INVALID",
                category="dependency",
                file="package.json",
                message=f"Failed to parse package.json: {str(e)}",
                severity="error",
                repairable=True,
                suggested_fix="Re-initialize package.json with valid syntax."
            ))
            return errors, warnings

        # Gather listed dependencies
        deps: Set[str] = set()
        for key in ["dependencies", "devDependencies"]:
            if key in pkg_data and isinstance(pkg_data[key], dict):
                deps.update(pkg_data[key].keys())

        # Scan code files for package imports
        imported_packages: Set[str] = set()
        
        # Regex patterns for imports
        # matches: import ... from 'package' or import 'package'
        import_patterns = [
            re.compile(r"\bfrom\s+['\"]([^'\"]+)['\"]"),
            re.compile(r"\bimport\s+['\"]([^'\"]+)['\"]"),
            re.compile(r"\brequire\(['\"]([^'\"]+)['\"]\)")
        ]

        for file in project.files:
            # Only scan JS/TS/JSX/TSX files
            if not file.path.endswith((".js", ".ts", ".jsx", ".tsx")):
                continue
            
            lines = file.content.splitlines()
            for line_idx, line in enumerate(lines, start=1):
                for pattern in import_patterns:
                    for match in pattern.finditer(line):
                        module_path = match.group(1).strip()
                        # Ignore relative imports
                        if module_path.startswith((".", "/", "~", "@/")):
                            continue
                        
                        # Extract the base package name (e.g. 'lucide-react/dist' -> 'lucide-react')
                        # Scoped packages (e.g. '@types/react') keep the first two segments
                        parts = module_path.split("/")
                        if module_path.startswith("@") and len(parts) >= 2:
                            pkg_name = f"{parts[0]}/{parts[1]}"
                        else:
                            pkg_name = parts[0]
                        
                        imported_packages.add(pkg_name)

                        # Check if imported package is missing in package.json
                        if pkg_name not in deps and pkg_name != "react" and not pkg_name.startswith("node:"):
                            errors.append(ValidationError(
                                code="ERR_DEP_MISSING",
                                category="dependency",
                                file=file.path,
                                message=f"Package '{pkg_name}' is imported but not declared in package.json.",
                                severity="error",
                                line=line_idx,
                                repairable=True,
                                suggested_fix=f"Install '{pkg_name}' dependency into package.json."
                            ))

        # Check for unused dependencies
        for dep in deps:
            if dep not in imported_packages and dep not in EXCLUDED_FROM_UNUSED and not dep.startswith("@types/"):
                warnings.append(ValidationError(
                    code="ERR_DEP_UNUSED",
                    category="dependency",
                    file="package.json",
                    message=f"Dependency '{dep}' is listed in package.json but never imported in code.",
                    severity="warning",
                    repairable=True,
                    suggested_fix=f"Remove '{dep}' from package.json if it is no longer required."
                ))

        return errors, warnings

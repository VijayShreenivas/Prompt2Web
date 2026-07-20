import re
from pathlib import Path
from typing import List, Tuple
from app.models.project import ProjectObject
from app.services.validation.base import BaseValidator
from app.services.validation.models import ValidationError

class TypeScriptValidator(BaseValidator):
    @property
    def name(self) -> str:
        return "typescript_validator"

    def validate(self, project: ProjectObject) -> Tuple[List[ValidationError], List[ValidationError]]:
        errors: List[ValidationError] = []
        warnings: List[ValidationError] = []

        # Map all existing files by normalized path for fast checks
        # e.g. "src/components/Navbar.tsx" -> ProjectFile
        project_files = {f.path.replace("\\", "/"): f for f in project.files}

        # Import statements pattern (extracting target path)
        import_rx = re.compile(r"\b(?:import|export)\s+(?:.*?\s+from\s+)?['\"]([^'\"]+)['\"]")

        for file in project.files:
            # Only scan JS/TS/JSX/TSX files
            if not file.path.endswith((".js", ".ts", ".jsx", ".tsx")):
                continue

            lines = file.content.splitlines()
            importer_dir = str(Path(file.path).parent).replace("\\", "/")
            if importer_dir == ".":
                importer_dir = ""

            for line_idx, line in enumerate(lines, start=1):
                match = import_rx.search(line)
                if not match:
                    continue

                import_path = match.group(1).strip()
                
                # We only check relative paths (starting with . or ..)
                if not import_path.startswith((".", "..")):
                    continue

                # Resolve the relative path
                # Path(importer_dir, import_path) resolves it
                try:
                    # Clean up backslashes/duplicate slashes
                    resolved_raw = str(Path(importer_dir) / import_path).replace("\\", "/")
                    # Normalize '.' and '..' components
                    parts = resolved_raw.split("/")
                    stack: List[str] = []
                    for part in parts:
                        if part == "." or part == "":
                            continue
                        if part == "..":
                            if stack:
                                stack.pop()
                        else:
                            stack.append(part)
                    resolved_path = "/".join(stack)
                except Exception:
                    # If resolution fails, flag unresolved
                    errors.append(ValidationError(
                        code="ERR_TS_UNRESOLVED_IMPORT",
                        category="typescript",
                        file=file.path,
                        message=f"TypeScript Error: Invalid import path syntax '{import_path}'.",
                        severity="error",
                        line=line_idx,
                        repairable=False,
                        suggested_fix="Correct the relative path syntax."
                    ))
                    continue

                # Check if resolved path directly matches an existing file, or checks with extensions
                possible_extensions = ["", ".tsx", ".ts", ".jsx", ".js", ".css", ".json", "/index.tsx", "/index.ts"]
                found = False
                for ext in possible_extensions:
                    candidate = f"{resolved_path}{ext}"
                    if candidate in project_files:
                        found = True
                        break

                if not found:
                    errors.append(ValidationError(
                        code="ERR_TS_UNRESOLVED_IMPORT",
                        category="typescript",
                        file=file.path,
                        message=f"TypeScript Error: Cannot find module '{import_path}' relative to '{file.path}'.",
                        severity="error",
                        line=line_idx,
                        repairable=True,
                        suggested_fix=f"Verify the file exist and correct the relative import path to match the target file location."
                    ))

        return errors, warnings

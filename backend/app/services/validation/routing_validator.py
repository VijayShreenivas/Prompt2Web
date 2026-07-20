import re
from typing import List, Tuple, Set
from app.models.project import ProjectObject
from app.services.validation.base import BaseValidator
from app.services.validation.models import ValidationError

class RoutingValidator(BaseValidator):
    @property
    def name(self) -> str:
        return "routing_validator"

    def validate(self, project: ProjectObject) -> Tuple[List[ValidationError], List[ValidationError]]:
        errors: List[ValidationError] = []
        warnings: List[ValidationError] = []

        # Route matching patterns
        # e.g., <Route path="/about" element={<AboutPage />} />
        route_element_rx = re.compile(r"<Route\s+[^>]*?element\s*=\s*\{\s*<\s*([A-Za-z0-9_]+)\s*/?>\s*\}", re.IGNORECASE)

        for file in project.files:
            if not file.path.endswith((".tsx", ".jsx", ".ts", ".js")):
                continue

            content = file.content
            lines = content.splitlines()

            # Find all Route elements and extract components referenced in the current file
            referenced_routes: Set[Tuple[str, int]] = set()
            for line_idx, line in enumerate(lines, start=1):
                for match in route_element_rx.finditer(line):
                    comp_name = match.group(1).strip()
                    referenced_routes.add((comp_name, line_idx))

            if not referenced_routes:
                continue

            # Gather all defined or imported symbols in the file to verify if the route element component is resolved
            defined_symbols = set()
            
            # Find imports
            import_pattern = re.compile(
                r"import\s+(?:([A-Za-z0-9_]+)|(?:\{\s*([^{}]+?)\s*\})|(?:\*\s+as\s+([A-Za-z0-9_]+)))\s+from",
                re.MULTILINE
            )
            for imp_match in import_pattern.finditer(content):
                default_imp, curly_imps, namespace_imp = imp_match.groups()
                if default_imp:
                    defined_symbols.add(default_imp)
                if namespace_imp:
                    defined_symbols.add(namespace_imp)
                if curly_imps:
                    for name in curly_imps.split(","):
                        name = name.strip()
                        if " as " in name:
                            defined_symbols.add(name.split(" as ")[1].strip())
                        else:
                            defined_symbols.add(name)

            # Find local functions/classes
            local_func_rx = re.compile(r"\b(function|const|class)\s+([A-Za-z0-9_]+)\b")
            for local_match in local_func_rx.finditer(content):
                defined_symbols.add(local_match.group(2))

            # Include standard React globals
            defined_symbols.add("React")

            # Check if route element components exist
            for comp_name, line_no in referenced_routes:
                if comp_name not in defined_symbols:
                    errors.append(ValidationError(
                        code="ERR_ROUTE_MISSING_ELEMENT",
                        category="routing",
                        file=file.path,
                        message=f"Routing Error: Component '{comp_name}' referenced in Route element is not imported or defined.",
                        severity="error",
                        line=line_no,
                        repairable=True,
                        suggested_fix=f"Import component '{comp_name}' at the top of the file '{file.path}' so the router can resolve it."
                    ))

        return errors, warnings

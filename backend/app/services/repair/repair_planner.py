import logging
from typing import List, Set, Dict, Tuple
from app.models.project import ProjectObject
from app.schemas.validation import ValidationResultSchema, ValidationErrorSchema
from app.services.repair.repair_models import RepairPlan, RepairStep

logger = logging.getLogger("prompt2web.repair.planner")

# Code to priority mapping (lower is higher priority)
PRIORITY_MAP = {
    "ERR_DEP_PACKAGE_JSON_MISSING": 1,
    "ERR_DEP_PACKAGE_JSON_INVALID": 1,
    "ERR_DEP_MISSING": 1,
    "ERR_DEP_UNUSED": 1,
    "ERR_REACT_MISSING_IMPORT": 2,
    "ERR_ROUTE_MISSING_ELEMENT": 3,
    "ERR_REACT_JSX_SYNTAX": 4,
    "ERR_TS_UNRESOLVED_IMPORT": 5,
    "ERR_CSS_INVALID_TAILWIND": 6,
    "ERR_HTML_MISSING_ASSET": 7,
    "ERR_HTML_BROKEN_LINK": 7,
}

class RepairPlanner:
    """Consumes ValidationResult to design a sequence of repair actions."""

    def plan(self, result: ValidationResultSchema, project: ProjectObject) -> RepairPlan:
        logger.info(f"Planning repairs for project: {project.id} | errors: {result.error_count} | warnings: {result.warning_count}")

        # Combine all errors and warnings
        all_issues: List[ValidationErrorSchema] = result.errors + result.warnings
        
        repairable_errors: List[ValidationErrorSchema] = []
        non_repairable_errors: List[ValidationErrorSchema] = []
        
        for issue in all_issues:
            if issue.repairable:
                repairable_errors.append(issue)
            else:
                non_repairable_errors.append(issue)

        repair_steps: List[RepairStep] = []
        
        # Deduplication tracker for packages / files to avoid redundant steps
        # e.g., missing package -> add package.json dependency once
        added_dependencies: Set[str] = set()
        added_tailwind_fixes: Set[str] = set()

        for issue in repairable_errors:
            code = issue.code
            file = issue.file
            priority = PRIORITY_MAP.get(code, 8)

            # Deduplication for ERR_DEP_MISSING
            if code == "ERR_DEP_MISSING":
                # Message is: "Package 'x' is imported but not declared in package.json."
                pkg_name = issue.message.split("'")[1] if "'" in issue.message else ""
                if pkg_name in added_dependencies:
                    continue
                added_dependencies.add(pkg_name)
                
                repair_steps.append(RepairStep(
                    error_code=code,
                    target_file="package.json",
                    affected_symbol=pkg_name,
                    action="install_dependency",
                    description=f"Add missing package '{pkg_name}' dependency into package.json.",
                    priority=priority
                ))
                continue

            if code == "ERR_DEP_UNUSED":
                pkg_name = issue.message.split("'")[1] if "'" in issue.message else ""
                repair_steps.append(RepairStep(
                    error_code=code,
                    target_file="package.json",
                    affected_symbol=pkg_name,
                    action="remove_dependency",
                    description=f"Remove unused package '{pkg_name}' dependency from package.json.",
                    priority=priority
                ))
                continue

            # Deduplication for ERR_CSS_INVALID_TAILWIND
            if code == "ERR_CSS_INVALID_TAILWIND":
                if file in added_tailwind_fixes:
                    continue
                added_tailwind_fixes.add(file)
                
                repair_steps.append(RepairStep(
                    error_code=code,
                    target_file=file,
                    affected_symbol="Tailwind Directives",
                    action="repair_tailwind_directives",
                    description="Inject standard Tailwind directives at the top of the CSS file.",
                    priority=priority
                ))
                continue

            # Route missing component check
            if code == "ERR_ROUTE_MISSING_ELEMENT":
                comp_name = issue.message.split("'")[1] if "'" in issue.message else ""
                repair_steps.append(RepairStep(
                    error_code=code,
                    target_file=file,
                    affected_symbol=comp_name,
                    action="auto_import_component",
                    description=f"Import component '{comp_name}' at the top of route config '{file}' to fix broken routing.",
                    priority=priority
                ))
                continue

            # React missing import
            if code == "ERR_REACT_MISSING_IMPORT":
                comp_name = issue.message.split("'")[1] if "'" in issue.message else ""
                repair_steps.append(RepairStep(
                    error_code=code,
                    target_file=file,
                    affected_symbol=comp_name,
                    action="auto_import_component",
                    description=f"Import component '{comp_name}' at the top of '{file}' to resolve JSX reference error.",
                    priority=priority
                ))
                continue

            # TypeScript unresolved relative import
            if code == "ERR_TS_UNRESOLVED_IMPORT":
                module_name = issue.message.split("'")[1] if "'" in issue.message else ""
                repair_steps.append(RepairStep(
                    error_code=code,
                    target_file=file,
                    affected_symbol=module_name,
                    action="fix_ts_import_path",
                    description=f"Correct relative import path '{module_name}' inside '{file}'.",
                    priority=priority
                ))
                continue

            # HTML broken link
            if code == "ERR_HTML_BROKEN_LINK":
                link_id = issue.message.split("'")[1] if "'" in issue.message else ""
                repair_steps.append(RepairStep(
                    error_code=code,
                    target_file=file,
                    affected_symbol=link_id,
                    action="repair_html_link",
                    description=f"Fix broken anchor link to '{link_id}' in '{file}'.",
                    priority=priority
                ))
                continue

            # HTML missing local asset
            if code == "ERR_HTML_MISSING_ASSET":
                asset_path = issue.message.split("'")[1] if "'" in issue.message else ""
                repair_steps.append(RepairStep(
                    error_code=code,
                    target_file=file,
                    affected_symbol=asset_path,
                    action="create_placeholder_asset",
                    description=f"Create a placeholder file at '{asset_path}' to satisfy HTML image reference.",
                    priority=priority
                ))
                continue

            # Generic/Fallback deterministic strategy
            repair_steps.append(RepairStep(
                error_code=code,
                target_file=file,
                affected_symbol="General",
                action="generic_autofix",
                description=issue.message,
                priority=priority
            ))

        # Sort steps by priority (lower priority values first)
        repair_steps.sort(key=lambda s: s.priority)

        # Check if AI Provider is required for non-repairable issues
        requires_ai = len(non_repairable_errors) > 0

        # Unique target files in priority order
        seen_files = set()
        priority_order = []
        for step in repair_steps:
            if step.target_file not in seen_files:
                seen_files.add(step.target_file)
                priority_order.append(step.target_file)

        estimated_iterations = 1
        if requires_ai:
            estimated_iterations += 1
            
        summary = f"Plan contains {len(repair_steps)} repair step(s). "
        if requires_ai:
            summary += f"Requires AI support for {len(non_repairable_errors)} non-repairable error(s)."
        else:
            summary += "All issues can be repaired deterministically."

        return RepairPlan(
            repairable_errors=repairable_errors,
            non_repairable_errors=non_repairable_errors,
            repair_steps=repair_steps,
            priority_order=priority_order,
            estimated_iterations=estimated_iterations,
            requires_ai=requires_ai,
            summary=summary
        )

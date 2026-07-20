import time
import logging
from typing import List, Set, Tuple
from app.models.project import ProjectObject
from app.services.validation import validation_service
from app.services.repair.repair_planner import RepairPlanner
from app.services.repair.repair_registry import repair_registry
from app.services.repair.repair_models import RepairResult, RepairPlan
from app.providers.registry import get_provider

logger = logging.getLogger("prompt2web.repair.engine")

class AutoFixEngine:
    """Iteratively plans and applies deterministic or AI-assisted fixes to validation errors."""

    def __init__(self) -> None:
        self._planner = RepairPlanner()

    async def fix(
        self,
        project: ProjectObject,
        provider_name: str | None = None
    ) -> Tuple[ProjectObject, RepairResult]:
        start_time = time.perf_counter()
        iterations = 0
        max_iterations = 3
        strategies_used: Set[str] = set()
        initial_errors: List[str] = []

        logger.info(f"AutoFixEngine: Starting repair session for project {project.id}")

        # Run first validation check
        val_res = validation_service.validate(project)
        project.validation = val_res
        
        if not val_res.errors and not val_res.warnings:
            duration_ms = int((time.perf_counter() - start_time) * 1000)
            return project, RepairResult(
                success=True,
                iterations=0,
                fixed_errors=[],
                remaining_errors=[],
                repair_duration_ms=duration_ms,
                strategies_used=[],
                summary="Project is already valid and has no warnings. No repairs needed."
            )

        # Capture initial error list
        initial_errors = [e.code for e in val_res.errors] + [w.code for w in val_res.warnings]

        while iterations < max_iterations:
            iterations += 1
            logger.info(f"AutoFixEngine: Iteration {iterations}/{max_iterations}")

            # Generate RepairPlan
            plan = self._planner.plan(val_res, project)
            if not plan.repair_steps and not plan.requires_ai:
                logger.info("AutoFixEngine: No further repair steps or AI fallback planned.")
                break

            # 1. Apply deterministic strategies
            for step in plan.repair_steps:
                strategy = repair_registry.get_strategy(step.action)
                if strategy:
                    try:
                        strategy(project, step)
                        strategies_used.add(step.action)
                    except Exception as e:
                        logger.error(f"AutoFixEngine: Strategy '{step.action}' failed: {str(e)}")

            # 2. Apply AI fallback if deterministic repair is impossible
            if plan.requires_ai:
                provider = get_provider(provider_name)
                # Fix each non-repairable error
                for issue in plan.non_repairable_errors:
                    target_file = project.get_file(issue.file)
                    if not target_file:
                        continue
                    
                    logger.info(f"AutoFixEngine: Running AI repair fallback for '{issue.file}' -> error: {issue.code}")
                    
                    # Construct repair prompt
                    prompt = (
                        f"You are an expert developer fixing a validation error in a React/HTML project.\n"
                        f"The file '{issue.file}' has a validation error:\n"
                        f"Error message: '{issue.message}'\n"
                        f"Category: '{issue.category}'\n\n"
                        f"Here is the current content of the file:\n"
                        f"```\n{target_file.content}\n```\n\n"
                        f"Please fix this validation error and return the full updated content of the file.\n"
                        f"Do NOT wrap the response in markdown code blocks or add any explanations. Output ONLY the raw corrected file code."
                    )
                    
                    try:
                        ai_fixed = await provider.generate_raw(prompt)
                        # Clean markdown formatting if present
                        ai_fixed = ai_fixed.strip()
                        if ai_fixed.startswith("```"):
                            lines = ai_fixed.splitlines()
                            if lines[0].startswith("```"):
                                lines = lines[1:]
                            if lines and lines[-1].strip() == "```":
                                lines = lines[:-1]
                            ai_fixed = "\n".join(lines).strip()
                            
                        target_file.content = ai_fixed
                        strategies_used.add("ai_fallback_fix")
                        logger.info(f"AutoFixEngine: Successfully applied AI fallback fix for '{issue.file}'")
                    except Exception as e:
                        logger.error(f"AutoFixEngine: AI fallback fix failed for '{issue.file}': {str(e)}")

            # Re-run validation
            val_res = validation_service.validate(project)
            project.validation = val_res

            if val_res.success:
                logger.info("AutoFixEngine: Project validation passed after repair step!")
                break

        duration_ms = int((time.perf_counter() - start_time) * 1000)
        final_errors = [e.code for e in val_res.errors] + [w.code for w in val_res.warnings]

        # Calculate fixed errors: initial list items no longer present in final list
        fixed_errors = []
        temp_final = list(final_errors)
        for code in initial_errors:
            if code in temp_final:
                temp_final.remove(code)
            else:
                fixed_errors.append(code)

        success = val_res.success
        summary = (
            f"Repair {'passed' if success else 'failed'} in {duration_ms}ms after {iterations} iterations. "
            f"Fixed {len(fixed_errors)} error(s), {len(final_errors)} remaining."
        )

        return project, RepairResult(
            success=success,
            iterations=iterations,
            fixed_errors=fixed_errors,
            remaining_errors=final_errors,
            repair_duration_ms=duration_ms,
            strategies_used=list(strategies_used),
            summary=summary
        )

autofix_engine = AutoFixEngine()

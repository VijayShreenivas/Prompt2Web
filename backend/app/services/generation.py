"""
Generation Service — the core orchestrator.
Coordinates: PromptBuilder → AIProvider → ResponseParser → ProjectBuilder
Never touches HTTP; that's the API layer's job.
"""
from __future__ import annotations

import logging
import time

from app.models.project import ProjectObject
from app.providers.registry import get_provider
from app.prompts.registry import get_prompt_builder
from app.parser.response_parser import ResponseParser
from app.builder.project_builder import ProjectBuilder

logger = logging.getLogger("prompt2web.services.generation")

_parser = ResponseParser()
_builder = ProjectBuilder()


class GenerationService:
    """
    Orchestrates the full generation pipeline.
    Stateless — safe to use as a singleton.
    """

    async def generate(
        self,
        prompt: str,
        project_type: str,
        provider_name: str | None = None,
        **context,
    ) -> tuple[ProjectObject, int]:
        """
        Run the full generation pipeline.

        Returns:
            Tuple of (ProjectObject, generation_time_ms)
        """
        start = time.perf_counter()
        logger.info(f"Starting generation | type={project_type} | provider={provider_name or 'default'}")

        # 1. Build optimized prompt
        builder = get_prompt_builder(project_type)
        engineered_prompt = builder.build(prompt, **context)
        logger.debug(f"Engineered prompt length: {len(engineered_prompt)} chars")

        # 2. Call AI provider
        provider = get_provider(provider_name)
        project = await provider.generate(engineered_prompt, project_type, **context)

        # 3. Persist to filesystem
        _builder.build(project)

        # 3.5. Run validation engine
        from app.services.validation import validation_service
        project.validation = validation_service.validate(project)

        # 3.6. Run repair planner & autofix if validation has errors
        if not project.validation.success:
            from app.services.repair import autofix_engine
            project, repair_res = await autofix_engine.fix(project, provider_name=provider_name)
            # Re-write fixed files to disk
            _builder.build(project)
            logger.info(f"Generation AutoFix complete | id={project.id} | {repair_res.summary}")

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        logger.info(f"Generation complete | id={project.id} | {elapsed_ms}ms | {project.file_count} files")

        return project, elapsed_ms

    async def edit(
        self,
        project_id: str,
        instruction: str,
        file_path: str | None = None,
        provider_name: str | None = None,
    ) -> tuple[ProjectObject, str]:
        """
        Apply a surgical edit instruction to an existing project.

        Uses EditPipeline to:
          1. Load the real project files from disk.
          2. Classify only the relevant files for the instruction.
          3. Build a targeted prompt (not a full regeneration prompt).
          4. Call the AI provider via generate_raw().
          5. Parse and merge only the changed files back into the project.
          6. Persist only the changed files to disk.

        Returns:
            Tuple of (updated ProjectObject, changes_summary)
        """
        from app.services.edit_pipeline import edit_pipeline

        logger.info(f"Starting edit | project={project_id} | file={file_path}")

        merged_project, summary = await edit_pipeline.run(
            project_id=project_id,
            instruction=instruction,
            file_path=file_path,
            provider_name=provider_name,
        )

        # Persist only the changed files to disk
        _builder.build(merged_project)

        logger.info(f"Edit complete | project={project_id} | {summary}")
        return merged_project, summary

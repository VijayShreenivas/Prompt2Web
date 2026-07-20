"""
Generation API routes.
Thin layer: receive request → delegate to service → return response.
No business logic here.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.project import (
    GenerateRequest,
    GenerateResponse,
    EditRequest,
    EditResponse,
    ProjectResponse,
    ProjectStatus,
    FileItem,
)
from app.services.generation import GenerationService
from app.api.deps import get_generation_service

router = APIRouter()
logger = logging.getLogger("prompt2web.api.generate")


def _build_project_response(project, generation_time_ms: int = 0) -> GenerateResponse:
    files = [
        FileItem(path=f.path, content=f.content, language=f.language)
        for f in project.files
    ]
    project_resp = ProjectResponse(
        id=project.id,
        status=ProjectStatus.COMPLETE,
        project_type=project.project_type,
        framework=project.framework,
        prompt=project.prompt,
        files=files,
        file_count=project.file_count,
        created_at=project.created_at.isoformat(),
        validation=project.validation,
    )
    return GenerateResponse(
        success=True,
        project=project_resp,
        generation_time_ms=generation_time_ms,
    )


@router.post(
    "/generate",
    response_model=GenerateResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate a new website project from a natural-language prompt",
)
async def generate_project(
    request: GenerateRequest,
    service: GenerationService = Depends(get_generation_service),
):
    """
    Accept a prompt and project type, run the generation pipeline,
    and return the structured project with all generated files.
    """
    try:
        project, elapsed_ms = await service.generate(
            prompt=request.prompt,
            project_type=request.project_type.value,
            provider_name=request.provider,
            style_preferences=request.style_preferences or {},
            reference_url=request.reference_url,
        )
        return _build_project_response(project, elapsed_ms)
    except Exception as exc:
        logger.exception("Generation failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Generation failed: {str(exc)}",
        )


@router.post(
    "/edit",
    response_model=EditResponse,
    status_code=status.HTTP_200_OK,
    summary="Apply a natural-language edit to an existing project",
)
async def edit_project(
    request: EditRequest,
    service: GenerationService = Depends(get_generation_service),
):
    try:
        project, summary = await service.edit(
            project_id=request.project_id,
            instruction=request.instruction,
            file_path=request.file_path,
            provider_name=request.provider,
        )
        files = [FileItem(path=f.path, content=f.content, language=f.language) for f in project.files]
        project_resp = ProjectResponse(
            id=project.id,
            status=ProjectStatus.COMPLETE,
            project_type=project.project_type,
            framework=project.framework,
            prompt=project.prompt,
            files=files,
            file_count=project.file_count,
            created_at=project.created_at.isoformat(),
            validation=project.validation,
        )
        return EditResponse(success=True, project=project_resp, changes_summary=summary)
    except Exception as exc:
        logger.exception("Edit failed")
        raise HTTPException(status_code=500, detail=str(exc))

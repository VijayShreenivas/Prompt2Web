"""
Project management API routes.
GET /project/{id}   — retrieve project metadata
GET /download/{id}  — get download URL / serve ZIP
GET /health         — health check
"""
import logging
from pathlib import Path
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from app.schemas.project import DownloadResponse
from app.core.config import settings
from app.builder.project_builder import ProjectBuilder
from app.services.preview import preview_manager

router = APIRouter()
logger = logging.getLogger("prompt2web.api.project")

_builder = ProjectBuilder()


@router.get(
    "/project/{project_id}",
    summary="Get project metadata by ID",
)
async def get_project(project_id: str):
    """
    Returns metadata for an existing project.
    NOTE: In production, fetch from a database.
    Currently inspects the filesystem.
    """
    project_dir = Path(settings.GENERATED_DIR) / project_id
    if not project_dir.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project '{project_id}' not found.",
        )

    files = [
        {"path": str(f.relative_to(project_dir)), "size_bytes": f.stat().st_size}
        for f in project_dir.rglob("*")
        if f.is_file()
    ]

    return {
        "id": project_id,
        "status": "complete",
        "file_count": len(files),
        "files": files,
        "created_at": datetime.utcfromtimestamp(project_dir.stat().st_ctime).isoformat(),
    }


@router.get(
    "/download/{project_id}",
    summary="Download a project as a ZIP archive",
)
async def download_project(project_id: str):
    """
    Packages the project as a ZIP and returns it as a file download.
    Creates the ZIP if it doesn't already exist.
    """
    project_dir = Path(settings.GENERATED_DIR) / project_id
    if not project_dir.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project '{project_id}' not found.",
        )

    zip_path = Path(settings.GENERATED_DIR) / f"{project_id}.zip"

    if not zip_path.exists():
        # Rebuild ZIP from filesystem
        import zipfile
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for file in project_dir.rglob("*"):
                if file.is_file():
                    zf.write(file, file.relative_to(project_dir))

    return FileResponse(
        path=str(zip_path),
        media_type="application/zip",
        filename=f"prompt2web-{project_id[:8]}.zip",
    )


@router.post(
    "/project/{project_id}/preview/start",
    summary="Start background Vite preview server for React project",
)
async def start_preview(project_id: str):
    project_dir = Path(settings.GENERATED_DIR) / project_id
    if not project_dir.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project '{project_id}' not found.",
        )
    instance = preview_manager.start_preview(project_id)
    return {
        "project_id": project_id,
        "status": instance.status,
        "port": instance.port,
        "logs": instance.logs,
        "error": instance.error,
    }


@router.get(
    "/project/{project_id}/preview/status",
    summary="Get status, port, and live logs of background preview server",
)
async def get_preview_status(project_id: str):
    instance = preview_manager.get_instance(project_id)
    return {
        "project_id": project_id,
        "status": instance.status,
        "port": instance.port,
        "logs": instance.logs,
        "error": instance.error,
    }


@router.post(
    "/project/{project_id}/preview/stop",
    summary="Stop background preview server",
)
async def stop_preview(project_id: str):
    preview_manager.stop_preview(project_id)
    return {"status": "ok"}

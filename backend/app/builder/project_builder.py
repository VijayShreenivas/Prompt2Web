"""
Project Builder — writes generated project files to the filesystem.
Responsible for creating clean project directories under `generated/`.
"""
from __future__ import annotations

import logging
import os
import shutil
import zipfile
from pathlib import Path

from app.models.project import ProjectObject
from app.core.config import settings

logger = logging.getLogger("prompt2web.builder")


class ProjectBuilder:
    """Writes a ProjectObject's files to disk and can package them as a ZIP."""

    def __init__(self) -> None:
        self.base_dir = Path(settings.GENERATED_DIR)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def build(self, project: ProjectObject) -> Path:
        """
        Write all project files to disk.

        Returns:
            Path to the project root directory.
        """
        project_dir = self.base_dir / project.id
        project_dir.mkdir(parents=True, exist_ok=True)

        for file in project.files:
            file_path = project_dir / file.path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(file.content, encoding="utf-8")
            logger.debug(f"Wrote: {file_path}")

        logger.info(f"Project {project.id} built at {project_dir} ({project.file_count} files).")
        return project_dir

    def package_zip(self, project: ProjectObject) -> Path:
        """
        Create a downloadable ZIP archive of the project.

        Returns:
            Path to the generated .zip file.
        """
        project_dir = self.base_dir / project.id
        if not project_dir.exists():
            self.build(project)

        zip_path = self.base_dir / f"{project.id}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for file in project.files:
                zf.writestr(str(file.path), file.content)

        logger.info(f"ZIP created: {zip_path}")
        return zip_path

    def cleanup(self, project_id: str) -> None:
        """Remove all artifacts for a given project ID."""
        project_dir = self.base_dir / project_id
        zip_file = self.base_dir / f"{project_id}.zip"

        if project_dir.exists():
            shutil.rmtree(project_dir)
        if zip_file.exists():
            zip_file.unlink()

        logger.info(f"Cleaned up project {project_id}.")

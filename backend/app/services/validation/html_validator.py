import re
from typing import List, Tuple
from app.models.project import ProjectObject
from app.services.validation.base import BaseValidator
from app.services.validation.models import ValidationError

class HTMLValidator(BaseValidator):
    @property
    def name(self) -> str:
        return "html_validator"

    def validate(self, project: ProjectObject) -> Tuple[List[ValidationError], List[ValidationError]]:
        errors: List[ValidationError] = []
        warnings: List[ValidationError] = []

        # Gather all project file paths for local asset resolution
        project_paths = {f.path.replace("\\", "/").lstrip("./").lstrip("/").lower() for f in project.files}

        # Regex patterns
        img_src_rx = re.compile(r'<img\s+[^>]*?src=["\']([^"\']+)["\']', re.IGNORECASE)
        href_rx = re.compile(r'<a\s+[^>]*?href=["\']([^"\']+)["\']', re.IGNORECASE)
        id_attr_rx = re.compile(r'id=["\']([^"\']+)["\']', re.IGNORECASE)

        for file in project.files:
            # Check HTML files or component templates (tsx/jsx/html)
            if not file.path.endswith((".html", ".tsx", ".jsx")):
                continue

            content = file.content
            lines = content.splitlines()

            # ── Check 1: Missing Local Assets (images) ────────────────────
            for line_idx, line in enumerate(lines, start=1):
                for match in img_src_rx.finditer(line):
                    src = match.group(1).strip()
                    # Skip absolute web URLs and empty src
                    if not src or src.startswith(("http://", "https://", "//", "data:")):
                        continue
                    
                    # Clean/resolve relative asset path
                    # e.g. "./assets/logo.png" -> "assets/logo.png"
                    cleaned_src = src.lstrip("./").lstrip("/").lower()
                    
                    # Verify if asset file exists in project paths
                    if cleaned_src not in project_paths:
                        errors.append(ValidationError(
                            code="ERR_HTML_MISSING_ASSET",
                            category="html",
                            file=file.path,
                            message=f"HTML Error: Missing local image asset '{src}'. File not found in project.",
                            severity="error",
                            line=line_idx,
                            repairable=True,
                            suggested_fix=f"Add the missing asset '{src}' to the project folders or correct the image src attribute."
                        ))

            # ── Check 2: Broken Local Anchor Links (#hash) ─────────────────
            # For each file, collect all defined IDs to check local fragment links
            defined_ids = set(id_attr_rx.findall(content))
            
            for line_idx, line in enumerate(lines, start=1):
                for match in href_rx.finditer(line):
                    href = match.group(1).strip()
                    if href.startswith("#") and len(href) > 1:
                        target_id = href[1:]
                        if target_id not in defined_ids:
                            warnings.append(ValidationError(
                                code="ERR_HTML_BROKEN_LINK",
                                category="html",
                                file=file.path,
                                message=f"HTML Warning: Broken internal page link '{href}'. Element with id='{target_id}' does not exist in this file.",
                                severity="warning",
                                line=line_idx,
                                repairable=True,
                                suggested_fix=f"Create an element with id='{target_id}' or correct the anchor link href."
                            ))

        return errors, warnings

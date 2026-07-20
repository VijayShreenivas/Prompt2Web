"""
Response Parser — converts raw AI output into structured ProjectObject instances.

Supports:
  1. JSON responses (preferred — structured output from modern LLMs)
  2. Markdown fenced code block responses (fallback)
  3. Plain text responses (last resort — wraps in a single index.html file)
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any

from app.models.project import ProjectObject, ProjectFile
from app.utils.id_generator import generate_project_id

logger = logging.getLogger("prompt2web.parser")


class ResponseParser:
    """Parses raw AI text responses into ProjectObject domain objects."""

    def parse(self, raw: str, project_type: str, prompt: str) -> ProjectObject:
        """
        Attempt to parse `raw` into a ProjectObject.
        Tries JSON → Markdown extraction → plain-text fallback.
        """
        project_data = (
            self._try_parse_json(raw)
            or self._try_extract_json_block(raw)
            or self._fallback_wrap(raw, project_type)
        )

        return self._build_project_object(project_data, project_type, prompt)

    # ── Strategies ──────────────────────────────────────────────────────────

    def _try_parse_json(self, raw: str) -> dict | None:
        """Try to parse the entire response as JSON."""
        try:
            data = json.loads(raw.strip())
            if isinstance(data, dict) and "files" in data:
                logger.debug("Parser: JSON parse succeeded.")
                return data
        except json.JSONDecodeError:
            pass
        return None

    def _try_extract_json_block(self, raw: str) -> dict | None:
        """Extract the first JSON code block from a Markdown response."""
        pattern = r"```(?:json)?\s*(\{.*?\})\s*```"
        match = re.search(pattern, raw, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(1))
                if isinstance(data, dict) and "files" in data:
                    logger.debug("Parser: JSON block extraction succeeded.")
                    return data
            except json.JSONDecodeError:
                pass
        return None

    def _fallback_wrap(self, raw: str, project_type: str) -> dict:
        """Wrap unstructured text output in a single-file project."""
        logger.warning("Parser: Falling back to plain-text wrap.")
        lang = "tsx" if project_type in ("react", "dashboard") else "html"
        filename = "App.tsx" if lang == "tsx" else "index.html"
        return {
            "project_type": project_type,
            "framework": "HTML / CSS / JavaScript",
            "files": [{"path": filename, "content": raw, "language": lang}],
        }

    # ── Assembly ─────────────────────────────────────────────────────────────

    def _build_project_object(self, data: dict, project_type: str, prompt: str) -> ProjectObject:
        raw_files: list[dict[str, Any]] = data.get("files", [])
        files = [
            ProjectFile(
                path=f.get("path", "unknown"),
                content=f.get("content", ""),
                language=f.get("language") or self._infer_language(f.get("path", "")),
            )
            for f in raw_files
            if isinstance(f, dict)
        ]

        return ProjectObject(
            id=generate_project_id(),
            project_type=data.get("project_type", project_type),
            framework=data.get("framework", "Unknown"),
            prompt=prompt,
            files=files,
            status="complete",
        )

    @staticmethod
    def _infer_language(path: str) -> str:
        ext_map = {
            ".html": "html", ".css": "css", ".js": "javascript",
            ".ts": "typescript", ".tsx": "tsx", ".jsx": "jsx",
            ".json": "json", ".md": "markdown", ".py": "python",
        }
        for ext, lang in ext_map.items():
            if path.endswith(ext):
                return lang
        return "text"

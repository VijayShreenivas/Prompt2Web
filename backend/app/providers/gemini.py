"""
Gemini AI Provider — uses Google's Gemini API (gemini-1.5-flash) to generate and edit websites.
"""
from __future__ import annotations

import logging
import httpx

from app.providers.base import AIProvider
from app.models.project import ProjectObject
from app.core.config import settings
from app.parser.response_parser import ResponseParser

logger = logging.getLogger("prompt2web.providers.gemini")


class GeminiProvider(AIProvider):
    """Gemini API Provider integration using HTTP REST requests."""

    @property
    def name(self) -> str:
        return "gemini"

    async def generate(self, prompt: str, project_type: str, **kwargs) -> ProjectObject:
        api_key = settings.GEMINI_API_KEY
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set in environment or config.")

        model = "gemini-3.1-flash-lite"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        safe_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {"Content-Type": "application/json"}
        
        payload = {
            "contents": [
                {
                    "parts": [{"text": prompt}]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json"
            }
        }

        logger.info(f"Request URL: {safe_url}")
        logger.info(f"Model: {model}")
        logger.info(f"Payload: {payload}")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=60
                )
                logger.info(f"HTTP Status Code: {response.status_code}")
                logger.info(f"Response Body: {response.text}")
                response.raise_for_status()
                res_data = response.json()
        except Exception as e:
            logger.exception(f"Exception occurred while calling {safe_url}")
            raise e

        try:
            raw_text = res_data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as e:
            logger.error(f"Invalid response structure from Gemini API: {res_data}")
            raise RuntimeError("Invalid response structure from Gemini API") from e

        # Delegate parsing to existing ResponseParser
        parser = ResponseParser()
        project = parser.parse(raw_text, project_type, prompt)
        project.metadata = {"provider": "gemini", "model": model}
        return project

    async def edit(self, project: ProjectObject, instruction: str, file_path: str | None = None) -> ProjectObject:
        api_key = settings.GEMINI_API_KEY
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set in environment or config.")

        # Construct edit prompt providing context of all existing files
        files_desc = []
        for f in project.files:
            files_desc.append(f"File: {f.path}\nContent:\n{f.content}\n")
        
        files_context = "\n---\n".join(files_desc)
        scope_instruction = f"Focus edits specifically on: {file_path}." if file_path else "Edit the appropriate files based on the instruction."

        edit_prompt = f"""You are an expert web developer.
An existing web project is defined below by its files:

{files_context}

The user wants to apply the following edit instruction to the project:
"{instruction}"

{scope_instruction}

OUTPUT FORMAT:
Return a JSON object in the exact same format representing the updated project files. Ensure you return the entire set of files for the project with their updated contents:
{{
  "project_type": "{project.project_type}",
  "framework": "{project.framework}",
  "files": [
    {{ "path": "filename", "content": "updated content", "language": "language" }}
  ]
}}
"""

        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent?key={api_key}"
        headers = {"Content-Type": "application/json"}
        
        payload = {
            "contents": [
                {
                    "parts": [{"text": edit_prompt}]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json"
            }
        }

        logger.info(f"Calling Gemini API generateContent endpoint for edit project_id={project.id}...")

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json=payload,
                headers=headers,
                timeout=settings.AI_TIMEOUT_SECONDS
            )
            response.raise_for_status()
            res_data = response.json()

        try:
            raw_text = res_data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as e:
            logger.error(f"Invalid response structure from Gemini API: {res_data}")
            raise RuntimeError("Invalid response structure from Gemini API") from e

        parser = ResponseParser()
        updated_project = parser.parse(raw_text, project.project_type, project.prompt)
        
        # Keep original project ID
        updated_project.id = project.id
        updated_project.metadata = {"provider": "gemini", "model": "gemini-3.1-flash-lite", "action": "edit"}
        return updated_project

    async def generate_raw(self, prompt: str) -> str:
        """
        Send a prompt to Gemini and return the raw text response.
        Used by EditPipeline for surgical edits.
        """
        api_key = settings.GEMINI_API_KEY
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set.")

        model = "gemini-3.1-flash-lite"
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=60)
            response.raise_for_status()
            res_data = response.json()

        try:
            return res_data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as e:
            raise RuntimeError("Invalid response structure from Gemini API") from e

    async def health_check(self) -> bool:
        return bool(settings.GEMINI_API_KEY)

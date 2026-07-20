from typing import List, Dict, Any, Optional
import json
import logging
from pydantic import BaseModel
from app.models.project import ProjectFile
from app.providers.base import AIProvider

logger = logging.getLogger("prompt2web.services.edit_planner")

class EditPlan(BaseModel):
    intent: str
    actions: List[str]
    target_files: List[str]
    ignored_files: List[str]
    priority_order: List[str]
    dependencies: Dict[str, List[str]]
    complexity: str  # "Low" | "Medium" | "High"
    new_files_required: bool
    existing_only: bool

class EditPlanner:
    """
    Analyzes the user instruction and candidate files to generate
    a structured plan detailing target files, complexity, and actions.
    """

    async def plan(
        self,
        instruction: str,
        project_metadata: dict,
        candidate_files: List[ProjectFile],
        provider: AIProvider,
    ) -> EditPlan:
        logger.info(f"Generating edit plan for instruction: '{instruction[:60]}'")

        # Describe the candidate files
        files_desc = []
        for f in candidate_files:
            files_desc.append(f"- Path: {f.path}\n  Size: {len(f.content)} chars\n")
        files_context = "\n".join(files_desc)

        prompt = f"""You are a senior system architect.
Generate a structured edit plan for the following edit request in a web application.

Instruction:
"{instruction}"

Project Metadata:
- Project Type: {project_metadata.get('project_type', 'react')}
- Framework: {project_metadata.get('framework', 'React + Vite + TypeScript')}

Candidate Files:
{files_context}

You must return a JSON object in the following format:
{{
  "intent": "Brief description of what the user wants to accomplish",
  "actions": [
    "Step 1: Description of change",
    "Step 2: Description of change"
  ],
  "target_files": ["list", "of", "files", "to", "be", "modified", "or", "created"],
  "ignored_files": ["list", "of", "files", "from", "the", "candidate", "list", "that", "must", "not", "be", "changed"],
  "priority_order": ["ordered", "list", "of", "target_files", "in", "the", "order", "they", "should", "be", "modified"],
  "dependencies": {{
    "file1": ["file2"]
  }},
  "complexity": "Low",
  "new_files_required": false,
  "existing_only": true
}}

Return ONLY the raw JSON object. Do not include markdown code block formatting (like ```json ... ```).
"""

        raw_response = await provider.generate_raw(prompt)
        
        # Clean up any potential markdown formatting
        cleaned = raw_response.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()

        try:
            parsed = json.loads(cleaned)
            return EditPlan(**parsed)
        except Exception as e:
            logger.exception("Failed to parse EditPlan JSON from provider response")
            # Return a generic fallback plan
            target = [f.path for f in candidate_files]
            return EditPlan(
                intent=f"Apply edit: {instruction}",
                actions=[f"Apply surgical edits based on: {instruction}"],
                target_files=[target[0]] if target else ["src/App.tsx"],
                ignored_files=target[1:] if len(target) > 1 else [],
                priority_order=[target[0]] if target else ["src/App.tsx"],
                dependencies={},
                complexity="Medium",
                new_files_required=False,
                existing_only=True
            )

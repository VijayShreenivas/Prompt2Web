"""
Abstract AI Provider interface.
All concrete AI providers (Gemini, OpenAI, Claude, Mock) must implement this.
Business logic never imports a concrete provider directly — only this interface.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from app.models.project import ProjectObject


class AIProvider(ABC):
    """Base interface for all AI generation providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable provider name."""
        ...

    @abstractmethod
    async def generate(self, prompt: str, project_type: str, **kwargs) -> ProjectObject:
        """
        Generate a complete project from the given prompt.

        Args:
            prompt: The enriched, engineered prompt string.
            project_type: One of 'html', 'react', 'landing', 'dashboard', etc.
            **kwargs: Provider-specific options (model, temperature, max_tokens, …).

        Returns:
            A fully populated ProjectObject.
        """
        ...

    @abstractmethod
    async def edit(self, project: ProjectObject, instruction: str, file_path: str | None = None) -> ProjectObject:
        """
        Apply a natural-language edit instruction to an existing project.

        Args:
            project: The existing ProjectObject to mutate.
            instruction: Natural-language edit instruction.
            file_path: Optional scope — only edit this file.

        Returns:
            Updated ProjectObject.
        """
        ...

    async def health_check(self) -> bool:
        """Verify the provider is reachable and configured. Default returns True."""
        return True

    async def generate_raw(self, prompt: str) -> str:
        """
        Send a prompt to the AI and return the raw text response without parsing.
        Used by EditPipeline to obtain the AI's surgical patch output.

        Default implementation calls generate() and serialises files back to JSON
        so subclasses that only implement generate() still work correctly.
        Override this in provider subclasses for efficiency.
        """
        import json
        # Fallback: use generate() and serialise back to raw JSON string
        project = await self.generate(prompt, "react")
        files = [
            {"path": f.path, "content": f.content, "language": f.language or ""}
            for f in project.files
        ]
        return json.dumps({"files": files})

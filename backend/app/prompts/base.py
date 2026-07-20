"""Abstract base class for all prompt builders."""
from abc import ABC, abstractmethod


class PromptBuilder(ABC):
    """Builds an optimized, engineered prompt from user input."""

    @abstractmethod
    def build(self, user_prompt: str, **context) -> str:
        """
        Transform a raw user prompt into an optimized prompt for the AI model.

        Args:
            user_prompt: Raw text from the user.
            **context: Additional context (style_preferences, reference_url, etc.).

        Returns:
            Fully engineered prompt string ready to send to an AI provider.
        """
        ...

    def _base_instructions(self) -> str:
        """Common instructions injected into every prompt."""
        return (
            "You are an expert web developer. Generate complete, production-ready code. "
            "Every file must be fully implemented — no placeholders or TODO comments. "
            "Return only code. Do not include explanations unless inside code comments."
        )

"""
Prompt Builder Registry.
Maps project_type strings → PromptBuilder instances.
"""
from __future__ import annotations

from app.prompts.base import PromptBuilder
from app.prompts.html import HTMLPromptBuilder
from app.prompts.react import ReactPromptBuilder
from app.prompts.landing import LandingPromptBuilder
from app.prompts.dashboard import DashboardPromptBuilder

_REGISTRY: dict[str, PromptBuilder] = {
    "html":       HTMLPromptBuilder(),
    "landing":    LandingPromptBuilder(),
    "portfolio":  HTMLPromptBuilder(),
    "multi_page": HTMLPromptBuilder(),
    "react":      ReactPromptBuilder(),
    "dashboard":  DashboardPromptBuilder(),
}

_DEFAULT = HTMLPromptBuilder()


def get_prompt_builder(project_type: str) -> PromptBuilder:
    """Return the appropriate prompt builder for the given project type."""
    return _REGISTRY.get(project_type, _DEFAULT)

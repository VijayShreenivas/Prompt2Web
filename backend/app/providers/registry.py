"""
Provider Registry — maps provider names to their classes.
Swap providers by changing DEFAULT_AI_PROVIDER in config or at runtime.
"""
from __future__ import annotations

import logging
from typing import Dict, Type

from app.providers.base import AIProvider
from app.providers.mock import MockProvider
from app.providers.gemini import GeminiProvider
from app.core.config import settings

logger = logging.getLogger("prompt2web.providers.registry")

# Registry: provider_name → provider class
_REGISTRY: Dict[str, Type[AIProvider]] = {
    "mock": MockProvider,
    "gemini": GeminiProvider,
    # Future providers — uncomment when API keys are configured:
    # "openai": OpenAIProvider,
    # "claude": ClaudeProvider,
}

# Singleton instances (lazy-initialized)
_instances: Dict[str, AIProvider] = {}


def get_provider(name: str | None = None) -> AIProvider:
    """
    Return a singleton provider instance by name.
    Falls back to DEFAULT_AI_PROVIDER from config if name is None.
    """
    provider_name = name or settings.DEFAULT_AI_PROVIDER

    if provider_name not in _REGISTRY:
        logger.warning(f"Unknown provider '{provider_name}', falling back to 'mock'.")
        provider_name = "mock"

    if provider_name not in _instances:
        _instances[provider_name] = _REGISTRY[provider_name]()
        logger.info(f"Initialized provider: {provider_name}")

    return _instances[provider_name]


def list_providers() -> list[str]:
    """Return all registered provider names."""
    return list(_REGISTRY.keys())


def register_provider(name: str, cls: Type[AIProvider]) -> None:
    """Dynamically register a new provider at runtime."""
    _REGISTRY[name] = cls
    logger.info(f"Registered new provider: {name}")

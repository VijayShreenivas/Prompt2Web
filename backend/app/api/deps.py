"""FastAPI dependency injection helpers."""
from functools import lru_cache
from app.services.generation import GenerationService


@lru_cache(maxsize=1)
def get_generation_service() -> GenerationService:
    """Singleton GenerationService for dependency injection."""
    return GenerationService()

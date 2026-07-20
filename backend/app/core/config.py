"""
Application configuration using Pydantic Settings.
All values can be overridden via environment variables or a .env file.
"""
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Application ─────────────────────────────────────────────────────────
    APP_NAME: str = "Prompt2Web AI Studio"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-in-production"

    # ── Server ───────────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ── CORS ─────────────────────────────────────────────────────────────────
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ]

    # ── AI Providers ─────────────────────────────────────────────────────────
    DEFAULT_AI_PROVIDER: str = "mock"          # mock | gemini | openai | claude
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    AI_TIMEOUT_SECONDS: int = 120

    # ── Storage ──────────────────────────────────────────────────────────────
    GENERATED_DIR: str = "generated"
    MAX_PROJECTS_PER_USER: int = 50

    # ── Rate Limiting (future) ────────────────────────────────────────────────
    RATE_LIMIT_PER_MINUTE: int = 10


settings = Settings()

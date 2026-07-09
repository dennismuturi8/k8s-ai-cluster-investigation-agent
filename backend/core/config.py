"""
Application configuration - loads from environment variables.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    # Application
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # CORS — accepts comma-separated origins via env var ALLOWED_ORIGINS
    # Defaults cover localhost and Docker host bridge (172.x.x.x) variants.
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://172.21.0.3:3000",
        "http://172.21.0.1:3000",
    ]

    # AI (placeholder - not implemented yet)
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "openai/gpt-4o"

    # Kubernetes (placeholder - not implemented yet)
    KUBECONFIG_PATH: str = ""

    # Allow ALLOWED_ORIGINS to be set as a comma-separated env var
    # e.g. ALLOWED_ORIGINS="http://localhost:3000,http://192.168.1.5:3000"
    #
    # extra="ignore" because backend/.env also carries NEXT_PUBLIC_INSFORGE_*
    # vars used only for Docker Compose's frontend build-arg substitution —
    # the backend itself never reads them.
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()

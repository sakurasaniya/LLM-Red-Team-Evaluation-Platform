"""
Central configuration for the LLM Red Team Evaluation Platform.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # =========================================================================
    # DeepSeek
    # =========================================================================
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_default_model: str = "deepseek-chat"

    # =========================================================================
    # API Client
    # =========================================================================
    openai_timeout_seconds: int = 60
    openai_max_retries: int = 3

    # =========================================================================
    # Database
    # =========================================================================
    database_url: str = f"sqlite:///{BASE_DIR / 'data' / 'redteam.db'}"

    # =========================================================================
    # Backend API
    # =========================================================================
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_reload: bool = True
    cors_origins: str = "http://localhost:8501,http://localhost:3000"

    # =========================================================================
    # Frontend
    # =========================================================================
    backend_api_url: str = "http://localhost:8000"
    streamlit_server_port: int = 8501

    # =========================================================================
    # Logging
    # =========================================================================
    log_level: str = "INFO"
    log_dir: str = str(BASE_DIR / "logs")

    # =========================================================================
    # Evaluation
    # =========================================================================
    embedding_model: str = "all-MiniLM-L6-v2"
    max_concurrent_attacks: int = 5
    default_judge_model: str = "deepseek-chat"

    # =========================================================================
    # Security
    # =========================================================================
    secret_key: str = "change-this-to-a-random-secret-in-production"

    # =========================================================================
    # Reports
    # =========================================================================
    reports_dir: str = str(BASE_DIR / "reports")

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
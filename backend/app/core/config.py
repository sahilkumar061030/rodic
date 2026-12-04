"""Typed, fail-fast configuration. Every tunable lives here and in .env.example."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    # --- app -------------------------------------------------------------
    app_name: str = "NH-XX Project Document Assistant"
    env: str = "development"
    api_prefix: str = ""
    log_level: str = "INFO"

    # --- db --------------------------------------------------------------
    database_url: str = "postgresql+asyncpg://rodic:rodic@db:5432/rodic"

    # --- auth ------------------------------------------------------------
    jwt_secret: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480
    demo_password: str = "Demo@1234"

    # --- cors ------------------------------------------------------------
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- variant ---------------------------------------------------------
    variant: str = "A"

    # --- embeddings ------------------------------------------------------
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dim: int = 384
    # "sentence-transformers" in production, "hash" in CI (no model download)
    embedding_backend: str = "sentence-transformers"
    embedding_batch_size: int = 32
    models_dir: Path = Path("/models")

    # --- retrieval -------------------------------------------------------
    min_cosine: float = 0.30
    top_k_vector: int = 30
    top_k_keyword: int = 30
    rrf_k: int = 60
    retrieval_top_k: int = 5
    not_found_message: str = "I could not find this in the documents."
    not_found_min_latency_ms: int = 400

    # --- llm -------------------------------------------------------------
    llm_provider: str = "mock"  # mock | gemini | ollama
    llm_model: str = "gemini-2.5-flash"
    llm_api_key: str = ""
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    ollama_base_url: str = "http://host.docker.internal:11434"
    llm_temperature: float = 0.0
    llm_max_tokens: int = 1200

    # --- uploads ---------------------------------------------------------
    upload_max_bytes: int = 25 * 1024 * 1024
    max_pages: int = 500
    pdf_dir: Path = Path("/data/pdfs")

    # --- queue -----------------------------------------------------------
    job_max_attempts: int = 3
    worker_poll_seconds: float = 1.0

    # --- rate limiting ---------------------------------------------------
    chat_rate_limit: str = "20/minute"

    seed_dir: Path = Field(default=Path("/app/seed_out"))

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

"""Centralized application configuration using pydantic-settings and python-dotenv."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from core.exceptions import ConfigurationError

load_dotenv()

SUPPORTED_EXTENSIONS: tuple[str, ...] = (".pdf", ".docx", ".txt", ".md", ".html")


class Settings(BaseSettings):
    """Typed application configuration loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    # Google Gemini API
    gemini_api_key: SecretStr | None = Field(default=None, alias="GEMINI_API_KEY")
    gemini_chat_model: str = Field(default="gemini-3.5-flash-lite", alias="GEMINI_CHAT_MODEL")
    gemini_embedding_model: str = Field(
        default="gemini-embedding-001", alias="GEMINI_EMBEDDING_MODEL"
    )
    gemini_temperature: float = Field(
        default=0.2, ge=0.0, le=2.0, alias="GEMINI_TEMPERATURE"
    )

    # Storage & Vector Store
    data_dir: Path = Field(default=Path("data"), alias="DATA_DIR")
    chroma_persist_dir: Path = Field(
        default=Path("data/chroma_db"), alias="CHROMA_PERSIST_DIR"
    )
    chroma_collection_name: str = Field(
        default="documents", alias="CHROMA_COLLECTION_NAME"
    )
    uploads_dir: Path = Field(default=Path("data/uploads"), alias="UPLOADS_DIR")
    registry_path: Path = Field(
        default=Path("data/registry.json"), alias="REGISTRY_PATH"
    )
    preferences_path: Path = Field(
        default=Path("data/preferences.json"), alias="PREFERENCES_PATH"
    )

    # Document Processing
    chunk_size: int = Field(default=1000, ge=100, le=8000, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=200, ge=0, le=4000, alias="CHUNK_OVERLAP")
    max_file_size_mb: int = Field(default=25, ge=1, le=200, alias="MAX_FILE_SIZE_MB")

    # Retrieval
    retrieval_top_k: int = Field(default=4, ge=1, le=20, alias="RETRIEVAL_TOP_K")
    search_mode: Literal["semantic", "keyword", "hybrid"] = Field(
        default="semantic", alias="SEARCH_MODE"
    )
    enable_reranking: bool = Field(default=False, alias="ENABLE_RERANKING")

    # UI Defaults
    default_language: Literal["ar", "en"] = Field(default="ar", alias="DEFAULT_LANGUAGE")
    default_theme: Literal["light", "dark"] = Field(default="light", alias="DEFAULT_THEME")

    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @model_validator(mode="after")
    def validate_chunking_bounds(self) -> "Settings":
        """Ensure chunk_overlap is strictly smaller than chunk_size."""
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be strictly less than CHUNK_SIZE.")
        return self

    @property
    def max_file_size_bytes(self) -> int:
        """Return maximum allowed upload size in bytes."""
        return self.max_file_size_mb * 1024 * 1024

    def ensure_directories(self) -> None:
        """Create required persistent directories if they do not exist."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)

    def get_api_key(self) -> str:
        """Return the raw Gemini API key or raise ConfigurationError if missing."""
        if self.gemini_api_key is None:
            raise ConfigurationError(
                "GEMINI_API_KEY is not configured.",
                error_code="missing_api_key",
            )
        value = self.gemini_api_key.get_secret_value().strip()
        if not value or value == "your_gemini_api_key_here":
            raise ConfigurationError(
                "GEMINI_API_KEY is empty or still set to the placeholder value.",
                error_code="missing_api_key",
            )
        return value

    def has_api_key(self) -> bool:
        """Return True if a non-placeholder Gemini API key is configured."""
        try:
            self.get_api_key()
            return True
        except ConfigurationError:
            return False


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    settings = Settings()
    settings.ensure_directories()
    return settings

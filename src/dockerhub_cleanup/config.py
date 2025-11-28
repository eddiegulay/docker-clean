"""Configuration management using pydantic-settings."""

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    dockerhub_username: str = Field(
        ...,
        description="Docker Hub username",
    )

    dockerhub_token: str = Field(
        ...,
        description="Docker Hub access token or password",
    )

    dockerhub_repo: str = Field(
        ...,
        description="Docker Hub repository in format 'username/repository'",
    )

    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)",
    )

    @field_validator("dockerhub_repo")
    @classmethod
    def validate_repo_format(cls, v: str) -> str:
        """Validate repository format is 'username/repository'."""
        if "/" not in v:
            raise ValueError(
                "DOCKERHUB_REPO must be in format 'username/repository'"
            )
        parts = v.split("/")
        if len(parts) != 2 or not all(parts):
            raise ValueError(
                "DOCKERHUB_REPO must be in format 'username/repository'"
            )
        return v

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is valid."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(
                f"LOG_LEVEL must be one of: {', '.join(valid_levels)}"
            )
        return v_upper


def load_settings() -> Settings:
    """Load and validate settings from environment."""
    try:
        return Settings()
    except Exception as e:
        print(f"Error loading configuration: {e}")
        print("\nRequired environment variables:")
        print("  - DOCKERHUB_USERNAME")
        print("  - DOCKERHUB_TOKEN")
        print("  - DOCKERHUB_REPO (format: username/repository)")
        print("\nOptional environment variables:")
        print("  - LOG_LEVEL (default: INFO)")
        raise SystemExit(1)

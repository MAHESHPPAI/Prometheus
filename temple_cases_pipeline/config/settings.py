"""
Settings module using Pydantic Settings for configuration management.
Loads from environment variables, .env file, and schema.yaml.
"""

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

import yaml
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Environment
    environment: str = Field(default="development", description="Runtime environment")

    # Paths
    data_dir: Path = Field(default=Path("./data"), description="Data directory")
    logs_dir: Path = Field(default=Path("./logs"), description="Logs directory")
    db_path: Path = Field(
        default=Path("./data/processed_docs.db"), description="SQLite database path"
    )
    config_dir: Path = Field(default=Path("./config"), description="Config directory")

    # Google Sheets
    google_credentials_path: Path | None = Field(
        default=None, description="Google service account JSON path"
    )
    google_sheet_id: str | None = Field(default=None, description="Google Sheet ID")

    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(default="json", description="Log format (json or text)")

    # Processing
    max_retries: int = Field(default=3, description="Max retry attempts")
    batch_size: int = Field(default=10, description="Batch processing size")

    # Schema configuration (loaded from YAML)
    _schema_config: Dict[str, Any] | None = None

    @field_validator("data_dir", "logs_dir", "config_dir", mode="before")
    @classmethod
    def resolve_path(cls, v: str | Path) -> Path:
        """Resolve and create directory if it doesn't exist."""
        path = Path(v).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    @field_validator("db_path", mode="before")
    @classmethod
    def resolve_db_path(cls, v: str | Path) -> Path:
        """Resolve database path and ensure parent directory exists."""
        path = Path(v).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def load_schema(self) -> Dict[str, Any]:
        """Load schema configuration from YAML file."""
        if self._schema_config is not None:
            return self._schema_config

        schema_path = self.config_dir / "schema.yaml"
        if not schema_path.exists():
            raise FileNotFoundError(f"Schema file not found: {schema_path}")

        with open(schema_path, "r", encoding="utf-8") as f:
            self._schema_config = yaml.safe_load(f)

        return self._schema_config

    @property
    def schema(self) -> Dict[str, Any]:
        """Get schema configuration."""
        return self.load_schema()

    @property
    def failed_dir(self) -> Path:
        """Get failed documents directory."""
        path = self.data_dir / "failed"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def processed_dir(self) -> Path:
        """Get processed documents directory."""
        path = self.data_dir / "processed"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def input_dir(self) -> Path:
        """Get input documents directory."""
        path = self.data_dir / "input"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_field_config(self, field_name: str) -> Dict[str, Any]:
        """Get configuration for a specific field."""
        fields = self.schema.get("fields", {})
        return fields.get(field_name, {})

    def get_column_mapping(self) -> List[Dict[str, Any]]:
        """Get column mapping for export."""
        return self.schema.get("columns", [])

    def get_parsing_config(self) -> Dict[str, Any]:
        """Get parsing configuration."""
        return self.schema.get("parsing", {})

    def get_validation_config(self) -> Dict[str, Any]:
        """Get validation configuration."""
        return self.schema.get("validation", {})

    def get_export_config(self) -> Dict[str, Any]:
        """Get export configuration."""
        return self.schema.get("export", {})

    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration."""
        return self.schema.get("logging", {})

    def get_error_handling_config(self) -> Dict[str, Any]:
        """Get error handling configuration."""
        return self.schema.get("error_handling", {})


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    Uses lru_cache to ensure singleton pattern.
    """
    return Settings()

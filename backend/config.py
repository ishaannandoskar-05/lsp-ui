"""Application configuration loaded from environment variables."""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    """Convert an environment variable string into a boolean."""
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_origins(raw_origins: str | None) -> list[str]:
    """Parse comma-separated CORS origins from FRONTEND_URL."""
    if not raw_origins:
        return ["http://localhost:5173", "http://127.0.0.1:5173"]
    return [origin.strip().rstrip("/") for origin in raw_origins.split(",") if origin.strip()]


class BaseConfig:
    """Shared base configuration for the LSP Flask backend."""

    FLASK_ENV: str = os.getenv("FLASK_ENV", "development")
    DEBUG: bool = _parse_bool(os.getenv("FLASK_DEBUG"), default=False)
    TESTING: bool = False

    SECRET_KEY: str = os.getenv("FLASK_SECRET_KEY", "")
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "")

    # PostgreSQL via SQLAlchemy
    SQLALCHEMY_DATABASE_URI: str = os.getenv("DATABASE_URL", "")
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    SQLALCHEMY_ENGINE_OPTIONS: dict = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    # JWT configuration
    JWT_ACCESS_TOKEN_EXPIRES: timedelta = timedelta(
        seconds=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES_SECONDS", "3600"))
    )
    JWT_TOKEN_LOCATION: list[str] = ["headers"]
    JWT_HEADER_NAME: str = "Authorization"
    JWT_HEADER_TYPE: str = "Bearer"

    # CORS origins for React frontend
    CORS_ORIGINS: list[str] = _parse_origins(os.getenv("FRONTEND_URL"))

    # Request size limit (1 MB)
    MAX_CONTENT_LENGTH: int = 1 * 1024 * 1024

    # Security / Login rate limiting
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = int(
        os.getenv("LOGIN_RATE_LIMIT_MAX_ATTEMPTS", "5")
    )
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = int(
        os.getenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "300")
    )


class DevelopmentConfig(BaseConfig):
    """Local development configuration."""

    DEBUG: bool = _parse_bool(os.getenv("FLASK_DEBUG"), default=False)


class ProductionConfig(BaseConfig):
    """Production configuration with strict secret validation."""

    DEBUG: bool = False


class TestingConfig(BaseConfig):
    """Automated testing configuration."""

    TESTING: bool = True
    DEBUG: bool = False
    SECRET_KEY: str = "test-flask-secret-key-do-not-use-in-prod"
    JWT_SECRET_KEY: str = "test-jwt-secret-key-do-not-use-in-prod"
    SQLALCHEMY_DATABASE_URI: str = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS: dict = {}
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 60


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def get_config(config_name: str | None = None) -> type[BaseConfig]:
    """Return the configuration class matching the requested environment."""
    env = (config_name or os.getenv("FLASK_ENV", "development")).strip().lower()
    return CONFIG_MAP.get(env, DevelopmentConfig)
